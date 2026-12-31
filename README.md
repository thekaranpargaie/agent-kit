# Council

Ask a hard question, and a small council of AI agents researches it, argues in a group chat, proposes ideas and votes. You watch it live, and you can join in.

- Every member is a whole person: a face, an age, a personality, what shaped them, what they believe at the start and what could change their mind.
- They answer each other, react to messages and vote in secret until everyone has voted.
- It works for any project: a design, an architecture, a plan, a name.

To see a finished one first, download [`council.html`](skills/council/example/council.html) and open it in a browser. The example is invented.

## Install for Claude Code

You need Node 18 or newer. There are no packages to install.

macOS or Linux:

```sh
git clone https://github.com/thekaranpargaie/council.git
mkdir -p ~/.claude/skills
cp -r council/skills/council ~/.claude/skills/
```

Windows (PowerShell):

```powershell
git clone https://github.com/thekaranpargaie/council.git
New-Item -ItemType Directory -Force "$HOME\.claude\skills" | Out-Null
Copy-Item council\skills\council "$HOME\.claude\skills\" -Recurse -Force
```

Then ask Claude Code: "Ask a council whether we should …"

The live view runs only on your own computer. A council uses a lot more tokens than a normal question, so keep it for decisions that matter.

## What is in this repo

| Path | What it is |
|---|---|
| [`skills/council/SKILL.md`](skills/council/SKILL.md) | The instructions Claude follows to run a council |
| [`skills/council/assets`](skills/council/assets) | The chat, voting and live view: one Node script and one page |
| [`skills/council/example`](skills/council/example) | A finished council to look at |

Today it works with Claude Code. Support for VS Code and other tools is planned.
