# Agent kit

Skills I made for AI agents, in groups. Take one, or take them all. Agents will go here too.

| Group | Skill | What it does |
|---|---|---|
| Thinking | [`council`](skills/council) | A small council of AI agents researches a hard question, argues in a group chat and votes. You watch it live, and you can join in. |
| Writing | [`human-writing`](skills/human-writing/SKILL.md) | Writes or rewrites text so it reads like a person wrote it. |

To see a finished council first, download [`council.html`](skills/council/example/council.html) and open it in a browser. The example is invented.

## Install for Claude Code

In Claude Code, add this repo once:

```
/plugin marketplace add thekaranpargaie/agent-kit
```

Then install the groups you want:

```
/plugin install thinking@agent-kit
/plugin install writing@agent-kit
```

### Or copy one skill by hand

macOS or Linux:

```sh
git clone https://github.com/thekaranpargaie/agent-kit.git
mkdir -p ~/.claude/skills
cp -r agent-kit/skills/council ~/.claude/skills/
```

Windows (PowerShell):

```powershell
git clone https://github.com/thekaranpargaie/agent-kit.git
New-Item -ItemType Directory -Force "$HOME\.claude\skills" | Out-Null
Copy-Item agent-kit\skills\council "$HOME\.claude\skills\" -Recurse -Force
```

Change `council` to the name of the skill you want.

## What each one needs

- **council**: Node 18 or newer. The live view runs only on your own computer. A council uses a lot more tokens than a normal question, so keep it for decisions that matter.
- **human-writing**: nothing.

## Try it

- "Ask a council whether we should …"
- "Make this sound human: …"

Today it works with Claude Code. Support for VS Code and other tools is planned.
