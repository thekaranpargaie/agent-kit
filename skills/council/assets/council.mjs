// The council's one tool: group chat, reactions, honest votes and the live view. Node 18 or newer, no packages.
//
// LEAD
//   node council.mjs init <folder>                make a new council folder (copies this tool and the view into it)
//   node council.mjs serve [port]                 the live view, on this computer only (prints the address)
//   node council.mjs lead round "Research"        open the next round of council.json
//   node council.mjs lead say "message"           also: lead result "the outcome in plain words"
//   node council.mjs tally                        totals, missing votes, dissent
//   node council.mjs export                       writes council.html: the whole chat, opens without a server
//
// MEMBERS: write everything for a round into outbox/<you>.json, then post it with ONE command.
//   node council.mjs <you> read                   only what is new since you last read (--all: everything)
//   node council.mjs <you> post                   posts outbox/<you>.json: a list, all of it or nothing
//     { "type": "status", "text": "what I am doing now" }
//     { "type": "find",   "text": "one finding", "url": "https://source" }     no source? add "guess": true
//     { "type": "say",    "text": "message", "to": "<who>", "re": 12 }         "re" is the message you answer
//                                                                              your view really moved? add "changed": true
//     { "type": "react",  "re": 12, "with": "agree" }                          agree disagree doubt love idea wow funny
//     { "type": "idea",   "idea": "short-id", "title": "Title", "text": "what it is, what it costs, how it could fail" }
//     { "type": "vote",   "idea": "short-id", "score": 4, "text": "why" }      1 to 5
//     { "type": "done",   "text": "what I finished" }                          last one of every round
//   node council.mjs <you> status "one line"      a single status, say or done also works from the command line
import fs from 'node:fs';
import http from 'node:http';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
const here = path.dirname(fileURLToPath(import.meta.url)), at = (...p) => path.join(here, ...p);
const file = at('chat.jsonl'), lock = at('.lock');
const stop = (why) => { console.error(why); process.exit(1); };
const args = process.argv.slice(2), whole = args.includes('--all');
const [who, type, ...rest] = args.filter((a) => a !== '--all');

if (who === 'init') {
  if (!type) stop('init needs a folder.');
  const to = path.resolve(type);
  if (fs.existsSync(path.join(to, 'chat.jsonl'))) stop('That folder already holds a council. Use a new one.');
  for (const d of ['notes', 'sketches', 'outbox']) fs.mkdirSync(path.join(to, d), { recursive: true });
  for (const f of ['council.mjs', 'index.html']) fs.copyFileSync(at(f), path.join(to, f));
  console.log(`Ready: ${to}\nNow write council.json and brief.md there.`);
  process.exit(0);
}
if (!fs.existsSync(at('council.json'))) stop('There is no council.json beside this file. Start with: node council.mjs init <folder>');

const REACTIONS = ['agree', 'disagree', 'doubt', 'love', 'idea', 'wow', 'funny', 'none']; // "none" takes a reaction back
const MOST = { status: 140, done: 140, find: 600, say: 600, idea: 1200, vote: 300, round: 80, result: 1500 }; // everyone pays for reading a long message
const setup = () => JSON.parse(fs.readFileSync(at('council.json'), 'utf8'));
const { members, rounds } = setup();
const ids = members.map((m) => m.id), all = () => (fs.existsSync(file) ? fs.readFileSync(file, 'utf8').split('\n').filter(Boolean).map((l) => JSON.parse(l)) : []);
if (new Set(ids).size !== ids.length || ids.some((i) => !/^[a-z][a-z0-9-]*$/.test(i) || ['lead', 'you', 'all', 'init', 'serve', 'tally', 'export', 'read'].includes(i))) stop('council.json: member ids must be different, lowercase, and not a word this tool uses.');

/** Who somebody is decides how they think, so a council does not start until every member is a whole person. */
const PROFILE = { name: 'their name', job: 'what they speak for', gender: 'woman, man or nonbinary', age: 'a number', personality: 'how they think and talk', influence: 'what in their life shaped that', believes: 'where they stand at the start', change: 'what could change their mind', blindspot: 'what they tend to miss' };
const unfinished = () => members.flatMap((m) => Object.keys(PROFILE).filter((k) => !m[k] || (k === 'age' && !(m.age > 0)) || (k === 'gender' && !['woman', 'man', 'nonbinary'].includes(m.gender))).map((k) => `${m.id}: "${k}" (${PROFILE[k]})`));

/** Ideas with the newest vote of each member, best first. Nobody can vote twice. */
const count = (list) => {
  const ideas = new Map(list.filter((m) => m.type === 'idea').map((m) => [m.idea, { id: m.idea, title: m.title, by: m.from, votes: {} }]));
  for (const m of list) if (m.type === 'vote') ideas.get(m.idea).votes[m.from] = { score: m.score, why: m.text };
  const out = [...ideas.values()].map((i) => ({ ...i, total: Object.values(i.votes).reduce((a, v) => a + v.score, 0), missing: ids.filter((m) => !i.votes[m]) }));
  return out.sort((a, b) => b.total - a.total);
};
const roundOf = (list) => rounds[list.filter((x) => x.type === 'round').length - 1] ?? '';
const allVoted = (list) => list.some((m) => m.type === 'vote') && count(list).every((i) => !i.missing.length);

/** The message as it will be saved, or an error in plain words. */
const checked = (m, from, list) => {
  const no = (why) => { throw new Error(`${m?.type ?? 'message'}: ${why}`); };
  if (!m || typeof m !== 'object') no('is not a message');
  const { type } = m, out = { from, type };
  if (!Object.hasOwn(MOST, type) && type !== 'react') no('unknown type');
  if ((type === 'round' || type === 'result') && from !== 'lead') no('only for the lead');
  if (from === 'you' && !['say', 'react'].includes(type)) no('not from the page');
  if (m.re != null) {
    out.re = +m.re;
    if (!list.some((x) => x.id === out.re && !['react', 'status', 'done', 'round'].includes(x.type))) no(`there is no message #${m.re} to answer`);
  }
  if (type === 'react') {
    if (!out.re) no('needs "re", the number of a message');
    if (!REACTIONS.includes(m.with)) no(`"with" is one of ${REACTIONS.join(', ')}`);
    return { ...out, with: m.with };
  }
  const text = String(m.text ?? '').trim();
  if (!text && type !== 'done') no('needs "text"');
  if (text.length > MOST[type]) no(`${text.length} characters, the most is ${MOST[type]}. Say it shorter; details go in your notes`);
  if (m.to) { if (![...ids, 'lead', 'you', 'all'].includes(m.to)) no(`there is no member called ${m.to}`); out.to = m.to; }
  if (m.url) { if (!/^https?:\/\//.test(m.url)) no('"url" must start with http'); out.url = m.url; }
  if (m.guess) out.guess = true;
  if (m.changed) { if (type !== 'say' || !ids.includes(from)) no('"changed" belongs to a "say" of a member'); out.changed = true; }
  if (type === 'round' && !list.some((x) => x.type === 'round') && unfinished().length) no(`council.json is missing\n  ${unfinished().join('\n  ')}`);
  if (type === 'round' && list.filter((x) => x.type === 'round').length >= rounds.length) no('council.json lists no further round');
  if (type === 'idea') {
    if (!/^[a-z0-9][a-z0-9-]*$/.test(m.idea ?? '') || !m.title) no('needs "idea" (a short-id) and "title"');
    if (list.some((x) => x.type === 'vote')) no('voting has begun, so ideas can no longer change');
    const old = list.find((x) => x.type === 'idea' && x.idea === m.idea);
    if (old && old.from !== from) no(`${old.from} already has an idea called ${m.idea}`);
    Object.assign(out, { idea: m.idea, title: String(m.title) });
  }
  if (type === 'vote') {
    if (!ids.includes(from)) no('only members vote');
    if (![1, 2, 3, 4, 5].includes(+m.score)) no('"score" is 1 to 5');
    if (!list.some((x) => x.type === 'idea' && x.idea === m.idea)) no(`there is no idea called ${m.idea}`);
    if (!/vote/i.test(roundOf(list))) no('the voting round is not open yet');
    Object.assign(out, { idea: m.idea, score: +m.score });
  }
  return { ...out, text };
};
/** Saves a list of messages in one go. One writer at a time; if one message is wrong, none is saved. */
const save = async (from, messages) => {
  for (let i = 0; ; i++) {
    try { fs.mkdirSync(lock); break; } catch { if (i > 200) throw new Error('The chat is locked. If nobody is writing, remove the .lock folder.'); await new Promise((r) => setTimeout(r, 25)); }
  }
  try {
    const list = all(), before = list.length;
    let id = list.at(-1)?.id ?? 0;
    for (const m of messages) list.push({ ...checked(m, from, list), id: ++id, at: new Date().toISOString() });
    const fresh = list.slice(before);
    fs.appendFileSync(file, fresh.map((m) => JSON.stringify(m) + '\n').join(''));
    return fresh;
  } finally { fs.rmdirSync(lock); }
};
const names = (dir) => (fs.existsSync(at(dir)) ? fs.readdirSync(at(dir)).filter((f) => !f.startsWith('.')) : []);
const state = () => { const list = all(); return { ...setup(), messages: list, tally: count(list), notes: names('notes'), sketches: names('sketches') }; };

/** What someone still has to read, as short as possible. */
const read = (me) => {
  const list = all(), seen = at('.seen', me), from = whole || !fs.existsSync(seen) ? 0 : +fs.readFileSync(seen, 'utf8');
  // In the first round everybody looks for themselves: whoever reads the others first only repeats them.
  const alone = ids.includes(me) && rounds.length > 1 && list.filter((m) => m.type === 'round').length <= 1, open = allVoted(list);
  let hidden = 0;
  for (const m of list) {
    if (m.id <= from || m.from === me || ['status', 'done'].includes(m.type)) continue;
    if ((alone && !['lead', 'you'].includes(m.from)) || (m.type === 'vote' && !open)) { hidden++; continue; }
    if (m.type === 'react') { console.log(`#${m.re} ${m.with}: ${m.from}`); continue; }
    const what = { find: ' found', idea: ` idea ${m.idea}`, vote: ` vote ${m.idea} ${m.score}`, round: ' ROUND', result: ' RESULT' }[m.type] ?? '';
    console.log(`#${m.id} ${m.from}${what}${m.to && m.to !== 'all' ? '>' + m.to : ''}${m.re ? ' re#' + m.re : ''}: ${m.title ? m.title + '. ' : ''}${m.text}${m.guess ? ' [guess]' : ''}${m.changed ? ' [changed my mind]' : ''}${m.url ? ' ' + m.url : ''}`);
  }
  if (hidden) console.log(alone ? `(${hidden} messages wait until the next round: look for yourself first)` : `(${hidden} votes stay hidden until everyone has voted)`);
  if (!alone && list.length) { fs.mkdirSync(at('.seen'), { recursive: true }); fs.writeFileSync(seen, String(list.at(-1).id)); }
};

if (who === 'tally') {
  const list = count(all()), most = members.length * 5;
  if (!list.length) stop('There are no ideas yet.');
  for (const i of list) console.log(`${i.id}: ${i.total}/${most} by ${i.by}. ${Object.entries(i.votes).map(([k, v]) => `${k} ${v.score}`).join(', ')}${i.missing.length ? `. MISSING: ${i.missing.join(', ')}` : ''}`);
  if (list.some((i) => i.missing.length)) console.log('\nNot finished: do not announce a result.');
  else {
    const [top, next] = list, best = (m) => Math.max(...list.map((i) => i.votes[m].score)), other = ids.filter((m) => top.votes[m].score < best(m));
    console.log(`\n${next?.total === top.total ? `TIE between ${list.filter((i) => i.total === top.total).map((i) => i.id).join(' and ')}` : `Leads: ${top.id}`}. ${other.length ? `Preferred another idea: ${other.join(', ')}.` : 'Every member gave it their highest score.'}`);
    for (const [k, v] of Object.entries(top.votes)) if (v.score <= 2) console.log(`Objection from ${k}: ${v.why}`);
  }
} else if (who === 'export') {
  const data = JSON.stringify(state()).replaceAll('<', '\\u003c');
  fs.writeFileSync(at('council.html'), fs.readFileSync(at('index.html'), 'utf8').replace('/*SAVED*/null', () => data));
  console.log(`Saved: ${at('council.html')}`);
} else if (who === 'serve') {
  const TYPES = { '.html': 'text/html; charset=utf-8', '.md': 'text/plain; charset=utf-8', '.png': 'image/png', '.jpg': 'image/jpeg', '.webp': 'image/webp', '.svg': 'image/svg+xml', '.css': 'text/css', '.js': 'text/javascript', '.woff2': 'font/woff2' };
  const server = http.createServer(async (q, s) => {
    const end = (code, body, kind = 'application/json') => s.writeHead(code, { 'content-type': kind, 'cache-control': 'no-store', 'x-content-type-options': 'nosniff' }).end(body);
    // Only this page on this computer: another website open in the browser must not read or write the chat.
    if (!/^(localhost|127\.0\.0\.1)(:\d+)?$/.test(q.headers.host ?? '')) return end(403);
    if (q.method === 'POST') {
      if (q.headers.origin !== 'http://' + q.headers.host || q.headers['content-type'] !== 'application/json') return end(403);
      let body = '';
      for await (const part of q) if ((body += part).length > 5000) return end(413);
      try { await save('you', [JSON.parse(body)]); return end(200, '{}'); } catch (e) { return end(422, JSON.stringify({ error: e.message })); }
    }
    let url;
    try { url = decodeURIComponent(new URL(q.url, 'http://x').pathname); } catch { return end(400); }
    if (url === '/state') { try { return end(200, JSON.stringify(state())); } catch { return end(503); } } // a file is being written: the page asks again
    const f = path.normalize(at(url === '/' ? 'index.html' : url)), kind = TYPES[path.extname(f)];
    if (!f.startsWith(here + path.sep) || !kind || !fs.existsSync(f)) return end(404);
    end(200, fs.readFileSync(f), kind);
  });
  server.on('error', (e) => stop(e.code === 'EADDRINUSE' ? 'That port is taken. Leave the port out to get a free one.' : e.message));
  server.listen(+(type ?? 0), '127.0.0.1', () => console.log(`Live view: http://localhost:${server.address().port}`));
} else if (who === 'read') read('lead');
else if (![...ids, 'lead'].includes(who)) stop(`Usage is at the top of council.mjs. Members: lead, ${ids.join(', ')}`);
else if (type === 'read') read(who);
else try {
  const box = at('outbox', `${who}.json`);
  if (type === 'post' && !fs.existsSync(box)) throw new Error(`Write your messages into outbox/${who}.json first.`);
  const list = type === 'post' ? [JSON.parse(fs.readFileSync(box, 'utf8').replace(/^\uFEFF/, ''))].flat() : [{ type, text: rest.join(' ') }];
  const saved = await save(who, list);
  if (type === 'post') fs.rmSync(box);
  console.log(`Posted ${saved.map((m) => '#' + m.id).join(' ')}`);
} catch (e) { stop(`Nothing was posted. ${e.message}`); }
