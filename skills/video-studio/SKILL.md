---
name: video-studio
description: Makes a whole video from one request, as a finished and checked MP4 with subtitles - launch video, explainer, animated number or chart, screen demo, or short ident. Asks a few plain questions, shows real pictures before the work starts, then records the voice, builds the pictures in code, makes the music, renders, mixes and checks. Use for "make me a video", "launch video", "explainer about...", "animate this number", "product demo video", "intro for my channel", or /video-studio. Not for editing footage somebody has filmed.
---

# Video studio

The goal is the best finished video, from however the person asked. Most are not video people: use plain words, and never show them a setting they did not ask about.

`S` is the `scripts` folder beside this file, `D` the project folder. Use `python3` on macOS and Linux. Each script explains itself with `--help`; read a script only when it fails.

**Always**
- Ask before you install, download or pay for anything.
- Never invent a number, name, price, result or quote. What the user did not give you is left out, or shown as "illustrative" on screen.
- `video-project.json` exists already? `python S/project.py show D` says what is done and what comes next. Do not ask again for what is approved.
- Save tokens by looking at sheets, not at single pictures: one full-size picture costs more than a whole sheet.

## 1. Plan

**Ask in one message, and only what the prompt leaves open.** Give the answers to pick from.
1. What must be right in it: names, price, date, place, and how people reach you? *(I'll type it / mention none)*
2. Do you have a photo, logo or web page of it? *(yes, here / no, draw it / do not show the real thing)*
3. Where will people see it first? *(phone, full screen / YouTube or a website / LinkedIn / not sure)* Phone, WhatsApp, a story or "not sure": `shorts` or `reels`. A slide, a TV, a website: `site`. The rest: `youtube`, `linkedin`. Several places: the first one now, the others later.
4. What should people do after it? *(come or buy / understand one thing / just smile)*

**Then state what you chose; do not ask:** the length (about 15 s for one thing to sell or a feeling, 30 to 40 s to explain something), a voice in the language they wrote in (Hinglish: `--lang hi`, words on screen in Roman letters), colours from their photo or logo, the mood of the music. "Change any of it in one word." The voice is the exception: they will hear two and pick.

**Say no early, always with an offer.**
- Filmed clips: this does not edit them. Offer photos, or a drawn video.
- A named song, a real person's face or voice, a drawn person who looks real: not possible here. Offer own music, own voices, a simple figure.
- Somebody's photo, logo or music: ask once whether they may use it.

**Get ready once.** Say that the words of the script go to Microsoft's free read-aloud service to become the voice, and that nothing else leaves the computer. Then:
```
python S/project.py init D --type launch|explainer|number|demo|mood|ident --place shorts|reels|youtube|linkedin|site --target SECONDS --lang en --brief "..."
python S/project.py tools D
```
`mood` is for a feeling, a greeting or a memory: nothing to explain or sell. No voice wanted: add `--voice off`; words on screen still go into `script`.

Something missing? One question for all of it, then `tools D --install`. Later videos need nothing.

**Write.** Read [references/story.md](references/story.md) and [references/look.md](references/look.md). A real product on screen? [references/product.md](references/product.md) first. Fill `point`, `picture` (the one picture that changes, in a sentence), `facts`, `peak`, `palest`, `script` and `beats` in the project file; the format is at the top of `project.py`. Then `python S/project.py script-check D`, and fix its warnings or say why not.

**A stranger reads it** when the video is over 30 s. Give a fresh agent only the script and who it is for: what is this, why care, what do I remember or do, which words were strange? Wrong answers mean a rewrite.

**Voices:** `python S/tts.py D --audition`. The lengths it prints are for you; their ear decides.

**Four pictures.** Read [references/styles.md](references/styles.md) for the look. Start `D/index.html` as in stage 3, but only for four moments: the first frame, the peak, the palest picture behind words, the last. Main picture, final colours, the user's own photo or logo, real words. No movement in between yet. `python S/captions.py D`, then `node S/render.mjs D --draft`. Look at the sheet and fix it before anyone else sees it. Nothing here is thrown away: the page grows into the video.

**STOP 1, one message:**
- the peak and the last picture, called "draft"
- the script with its length, and the facts you used that they did not type themselves
- the voice samples to pick from
- what you chose, in one line

They do not like the picture? One new drawing. Still not? Ask for an example they like; do not guess a third time. After the yes: `python S/project.py approve D plan`.

## 2. Voice

`python S/tts.py D --voice NAME` (it keeps the speed they heard), `python S/fit_beats.py D`, `python S/captions.py D`. No voice: only the last two. The pauses come from `lead` and `hold` in the beats; never stretch the sound. If `fit_beats.py` says ASK THE USER, ask before you build. An exact length ("20 seconds, not more"): `fit_beats.py D --lock 20`.

## 3. Build

Read the list at the top of `D/motion.js`. `D/index.html` is a body of exactly the video's size, `timeline.js`, `motion.js`, then your script with `M.start(t => ...)`.
- Everything on screen follows from `t` alone: no timers, no CSS animation, no `Math.random` (use `M.rnd`).
- Take times from `M.beat` and `M.at`, never typed in.
- Fonts and images are files in `D`. Captions drawn on the page carry `data-caption`, texture carries `data-decor`, what must be seen at the peak carries `data-peak`.

`node S/render.mjs D --look` checks size, reading time, place, contrast and whether the peak stands out. Fix every WARN or say why it stays. Then open the sheet, once per round of fixes, and ask of each picture: does it show what the voice says at that moment? Is anything still there that the words say is gone? Last, open one full-size still, of the peak.

## 4. Make

```
python S/score.py D/audio/score.wav --project D --style bright
node   S/render.mjs D
python S/encode.py D/frames D/silent.mp4 --fps 30
python S/mix.py D --video D/silent.mp4 --music D/audio/score.wav --out D/NAME.mp4
```

`bright` suits nearly everything; `cinematic`, with `--style trailer` in `tts.py` and `mix.py`, only a dark opening. Mark the beats where the music should change with `"turn": true`. A track the user owns can replace the score. No music: leave `--music` out. No voice and no music: `silent.mp4` is the video.

## 5. Check

`python S/check.py D D/NAME.mp4`, then open its sheet. By 3 seconds, without sound, could a stranger name the subject? Does the main picture change, or do cards keep arriving? Does the end show the one thing to remember?

**STOP 2:** the file, `captions.srt`, failed or skipped checks, and what you could not judge. You measured the sound but did not hear it: ask them to listen once on a phone. After the yes: `python S/project.py approve D final`. Other sizes only when asked; lay them out again, never crop.

## When they want a change

First ask "anything else?", and do all wishes in one go.

| Wish | Do again | Leave alone |
|---|---|---|
| Other voice or speed | `tts.py --voice NAME --rate=...`, `fit_beats.py`, `captions.py`, score, `--look`, all of stage 4 and 5 | the page |
| Some words | show the new words, `approve D plan`, `tts.py --only l3`, then as above | the other lines |
| Colour or picture | the page, `--look`, render (`--range 12,15` if only there), encode, mix, check | voice, score |
| Music | score if the mood changes, mix, check | everything else; open no sheet |
| New point or main picture | back to stage 1, with four new pictures | |

The same thing wrong a second time: stop and ask, with two small samples to choose from instead of another whole video. If they want to go on, go on.
