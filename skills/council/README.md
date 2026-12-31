# Council

A skill for Claude Code. Ask a hard question, and a small council of agents researches it, argues in a group chat, proposes ideas and votes. You watch it live, and you can join in.

- Every member is a whole person: a face, an age, a personality, what shaped them, what they believe at the start and what could change their mind.
- They answer each other, react to messages and vote in secret until everyone has voted.
- One of them checks the lead. Every claim the lead makes needs proof somebody can open, and what stays unproven is shown under the result.
- It works for any project: a design, an architecture, a plan, a name.

## Try it

1. Put this folder in `~/.claude/skills/council`.
2. Ask Claude Code: "Ask a council whether we should …"

To see a finished one first, open `example/council.html` in a browser. It is invented.

Needs Node 18 or newer. Nothing to install, and the view runs only on your own computer. A council uses a lot more tokens than a normal question, so keep it for decisions that matter.
