# Agent kit

Skills I made for AI agents, in groups. Take one, or take them all. Agents will go here too.

| Group | Skill | What it does |
|---|---|---|
| Thinking | [`council`](skills/council) | A small council of AI agents researches a hard question, argues in a group chat and votes, while one of them makes the lead prove its claims. You watch it live, and you can join in. |
| Writing | [`human-writing`](skills/human-writing/SKILL.md) | Writes or rewrites text so it reads like a person wrote it. |
| Video | [`video-studio`](skills/video-studio/SKILL.md) | Makes a whole video from one request: demo, launch, explainer, moving number, greeting. It asks a few plain questions, shows you real pictures before the work starts, then makes the voice, the moving pictures, music and subtitles, and checks the result. |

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
/plugin install video@agent-kit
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

## What is in video-studio

- **Your real page, not a drawing of it.** For a demo it takes sharp pictures of a page running on your computer and knows where every button is, so the pointer lands on the real one.
- **Pictures land on the word.** It knows when each word is spoken, and moves on it.
- **One command** from the finished page to the checked film. After a change it repeats only what the change needs: moving one click sound draws no frame again.
- **Checks before you see it**: words too small, too short or hard to read, a main moment nobody can see, numbers without a source, loudness.
- **A folder to post from**: the video, a small one for messengers, a cover, subtitles, and words for the post. A GIF if you want one.

The 10 second demo it was tested with took about 20 seconds from finished page to checked film, on a computer with 20 threads. Writing the script and drawing the page come before that and take longer.

## What each one needs

- **council**: Node 18 or newer. The live view runs only on your own computer. A council uses a lot more tokens than a normal question, so keep it for decisions that matter.
- **human-writing**: nothing.
- **video-studio**: Python 3.9 or newer, Node 18 or newer, Chrome or Edge, ffmpeg, and two free helpers, `edge-tts` and `puppeteer-core`. It finds out what is missing and asks once; the helpers are then there for every later video. It cannot edit filmed clips. The words of the script go to Microsoft's read-aloud service to become the voice; everything else stays on your computer. Used on Windows so far, not yet tried on macOS or Linux.

## Try it

- "Ask a council whether we should …"
- "Make this sound human: …"
- "Make a 30 second video that explains why …"
- "Make a demo of my app. It runs on http://localhost:3000"

Today it works with Claude Code. Support for VS Code and other tools is planned.
