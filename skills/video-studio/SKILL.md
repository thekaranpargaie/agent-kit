---
name: video-studio
description: Makes a whole video from one request, as a finished and checked MP4 with subtitles - launch video, explainer, animated number or chart, screen demo, or short ident. Asks a few plain questions, shows real pictures before the work starts, then records the voice, builds the pictures in code, makes the music, renders, mixes and checks. Use for "make me a video", "launch video", "explainer about...", "animate this number", "product demo video", "intro for my channel", or /video-studio. Shows a real page of the user's own product when there is one. Not for editing footage somebody has filmed.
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

**Look first.** The user gave a link, a file or a folder: open it (only that one) and drop every question it answers.

**Then ask in one message, only what is still open**, with answers to pick from. Four questions at most, two when you had something to look at. Never ask about colours, fonts or movement: you choose those.
1. What must be right in it: names, price, date, place, and how people reach you? *(I'll type it / mention none)* And the one that fits the kind of video:
   - a demo: which one task should people see done, and does it need a login? *(a login: ask for screenshots)*
   - a number: a share of what, from when to when, from what to what? *(not known: show only what they gave, no chart)*
   - an explanation of their own business: which reasons are true for you?
   - a greeting: whose name goes on it?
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

**Write.** Read [references/story.md](references/story.md) and [references/look.md](references/look.md). A real product on screen? [references/product.md](references/product.md) first. A product, a number or a mechanism as the main picture? [references/pieces.md](references/pieces.md). Fill `point`, `picture` (the one picture that changes, in a sentence), `look` (four choices with a reason from this subject), `facts`, `peak`, `palest`, `script` and `beats` in the project file; the format is at the top of `project.py`. Then `python S/project.py script-check D`, and fix its warnings or say why not.

**A stranger reads it** when the video is over 30 s. Give a fresh agent only the script and who it is for: what is this, why care, what do I remember or do, which words were strange? Wrong answers mean a rewrite.

**Voices:** `python S/tts.py D --audition`. The lengths it prints are for you; their ear decides.

**Four pictures.** Read [references/styles.md](references/styles.md) for the look. `init` put a starter in `D/index.html`; fill it as in stage 3, but only for four moments: the first frame, the peak, the palest picture behind words, the last. Main picture, final colours, the user's own photo or logo, real words. No movement in between yet. `python S/captions.py D`, then `node S/render.mjs D --draft`. Look at the sheet and fix it before anyone else sees it. Nothing here is thrown away: the page grows into the video.

**STOP 1, one message:**
- the peak and the last picture, called "draft"
- the script with its length, and the facts you used that they did not type themselves
- the voice samples to pick from
- what you chose, in one line

They do not like the picture? One new drawing. Still not? Ask for an example they like; do not guess a third time. After the yes: `python S/project.py approve D plan`.

## 2. Voice

`python S/make.py D --voice NAME`: it records at the speed they heard, times the beats and writes the captions. No voice: `fit_beats.py D`, `captions.py D`. The pauses come from `lead` and `hold` in the beats; never stretch the sound. If it says ASK THE USER, ask before you build. An exact length ("20 seconds, not more"): add `--lock 20`.

## 3. Build

Read the list at the top of `D/motion.js`, and use what is there before you write your own. The starter already sets the size, the headlines and the captions.
- Everything on screen follows from `t` alone: no timers, no CSS animation, no `Math.random` (use `M.rnd`).
- Take times from `M.beat` and `M.at`, never typed in: `M.at('b2', 'press')` is the moment that word is spoken.
- `M.sound('click', at)` for a press, a key or a tick that can be seen. None is fine too; in a film that is not a demo it usually is.
- Fonts and images are files in `D`. Captions drawn on the page carry `data-caption`, texture carries `data-decor`, what must be seen at the peak carries `data-peak` (in `M.screen`: `peak`).

`node S/render.mjs D --look` checks size, reading time, place, contrast, whether the peak stands out and whether headlines keep one place. Fix every WARN or say why it stays. Then open the sheet, once per round of fixes, and ask of each picture: does it show what the voice says at that moment? Is anything still there that the words say is gone? Last, open one full-size still, of the peak.

## 4. Make and check

`python S/make.py D --name NAME`: music and frames, film, mix, check. Run it again after any change; it repeats only what the change needs.

`--style bright` suits nearly everything; `cinematic` only a dark opening, with `--style trailer` in `tts.py`. Mark the beats where the music should change with `"turn": true`. The user's own track: `--music FILE`. None: `--no-music`.

Then open the sheet it names. By 3 seconds, without sound, could a stranger name the subject? Does the main picture change, or do cards keep arriving? Does the end show the one thing to remember?

Last, write `D/post.txt` from the approved facts (two or three sentences) and run `python S/ready.py D`. The folder `D/ready` holds all they need; `--gif 2,7` adds a silent loop of those seconds for a README or a mail.

**STOP 2:** the folder, with what each file is for (the video, a small one for WhatsApp, the cover, the subtitles to upload with it, words for the post), failed or skipped checks, and what you could not judge. You measured the sound but did not hear it: ask them to listen once on a phone. After the yes: `python S/project.py approve D final`. Another shape only when asked: a new folder with the same script, facts and `vo`, no new questions, the page laid out again, never cropped, and its four pictures shown first.

## When they want a change

First ask "anything else?", and do all wishes in one go.

| Wish | Do |
|---|---|
| Other voice or speed | `make.py D --voice NAME --rate=...`, `--look`, `make.py D` |
| Some words | show the new words, `approve D plan`, `tts.py D --only l3`, `fit_beats.py D`, `captions.py D`, `--look`, `make.py D` |
| Colour or picture | the page, `--look`, `make.py D` (`--range 12,15` if only there) |
| Music, or a small sound | `make.py D` with the new choice; open no sheet |
| New point or main picture | back to stage 1, with four new pictures |

The same thing wrong a second time: stop and ask, with two small samples to choose from instead of another whole video. If they want to go on, go on.
