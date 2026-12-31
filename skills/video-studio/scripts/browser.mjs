// Shared by render.mjs and screen.mjs: finds Chrome or Edge and puppeteer-core, and starts a clean browser that cannot reach the internet.
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { createRequire } from 'node:module';
import { fileURLToPath, pathToFileURL } from 'node:url';

const here = path.dirname(fileURLToPath(import.meta.url));
export const stop = (code, why) => { console.error(why); process.exit(code); };

/** Returns launch(): a new browser, without the user's logins, that reaches only files and this computer; and close(): ends them all. */
export const finder = async (folders) => {
  const chrome = process.env.CHROME_PATH ?? JSON.parse(fs.readFileSync(path.join(here, 'browsers.json'), 'utf8'))
    .map((f) => f.replace('LOCALAPPDATA', process.env.LOCALAPPDATA ?? '-').replace('HOME', os.homedir())).find((f) => fs.existsSync(f));
  if (!chrome) stop(3, 'Neither Chrome nor Edge was found. Set CHROME_PATH, or ask the user to install one.');
  let puppeteer;
  for (const folder of [...folders, process.env.VIDEO_STUDIO_MODULES, path.join(os.homedir(), '.video-studio')]) {
    if (puppeteer || !folder) continue;
    try { puppeteer = (await import(pathToFileURL(createRequire(path.join(path.resolve(folder), 'package.json')).resolve('puppeteer-core')).href)).default; } catch { /* not in this folder */ }
  }
  if (!puppeteer) stop(3, 'puppeteer-core is not installed. Run project.py tools and follow what it says.');
  const root = fs.mkdtempSync(path.join(os.tmpdir(), 'video-studio-')), open = new Set();
  let n = 0;
  const sweep = () => { for (const b of open) b.process()?.kill('SIGKILL'); fs.rmSync(root, { recursive: true, force: true, maxRetries: 10, retryDelay: 100 }); };
  process.on('exit', () => { try { sweep(); } catch { /* the system clears its temp folder */ } });
  for (const s of ['SIGINT', 'SIGTERM']) process.on(s, () => process.exit(130));
  const launch = async () => { const b = await puppeteer.launch({ executablePath: chrome, headless: true, userDataDir: path.join(root, String(n++)), args: ['--force-color-profile=srgb', '--hide-scrollbars', '--disable-background-networking', '--no-first-run', '--no-proxy-server',
    '--host-resolver-rules=MAP * ~NOTFOUND , EXCLUDE localhost , EXCLUDE *.localhost , EXCLUDE 127.0.0.1 , EXCLUDE [::1]'] }); open.add(b); return b; };
  /** Ends them at once. Asking them politely takes 4 to 6 s, and nothing in them is worth saving. */
  const close = async () => { await Promise.all([...open].map((b) => new Promise((r) => { const p = b.process(); if (!p || p.exitCode != null) return r(); p.once('exit', r); p.kill('SIGKILL'); }))); open.clear(); };
  return { launch, close };
};
