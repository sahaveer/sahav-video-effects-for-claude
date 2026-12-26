# Sahav Video Effects for Claude

**SahavEffects**: 36 video effects for talking-head videos, by Sahav. Use them with Claude Code or straight from the command line. They track your face, hands and outline, so words, cards and rooms can sit behind you, beside you or on your fingertips. Everything runs on your own computer.

- **Room:** change the mood of your room, swap it, or make it push, shrink or fall while you stay still.
- **Hands:** circle a word with your finger, hold up tags, throw a card, clap to reveal a wall.
- **Words and cards:** key words, polls, chat prompts, follow cards, stickers and app screens.
- **Bachi:** a small pixel character that walks, waves and points.

This is an independent project. It is not made or endorsed by Anthropic.

The full list with options is in [docs/EFFECTS.md](docs/EFFECTS.md).

## Set up

You need [FFmpeg](https://ffmpeg.org) and Python 3.10 or newer. Python 3.12 is what we used.

Windows:

```powershell
powershell -ExecutionPolicy Bypass -File scripts\setup.ps1
```

Mac or Linux:

```bash
bash scripts/setup.sh
```

## Use

On Mac or Linux, use `.venv/bin/python` in place of `.venv\Scripts\python.exe`.

```powershell
.venv\Scripts\python.exe scripts\fx.py --list
.venv\Scripts\python.exe scripts\fx.py room-push in.mp4 out.mp4 --start 3 --end 5
.venv\Scripts\python.exe scripts\fx.py key-words in.mp4 check.png --start 3 --end 5 --text "one|~idea~" --still 4
```

`--still` saves one picture, so you can check the look before a full render. For several effects in one video, use a plan:

```json
{"effects": [
  {"fx": "room-mood", "start": 1.0, "end": 4.0},
  {"fx": "finger-tags", "start": 5.0, "end": 8.0, "text": "step 1|step 2|step 3"}
]}
```

```powershell
.venv\Scripts\python.exe scripts\fx.py --plan plan.json in.mp4 out.mp4
```

It also works as a skill for Claude Code: put this folder in `.claude/skills/sahav-video-effects-for-claude`.

Only show real numbers, reviews and quotes on screen.

## Credit

SahavEffects are by **Sahav**, MIT licence. If you share the code, keep the licence and copyright line. A credit in your video is welcome but not required.

The engine that runs them, and effects 1-51, are by [Vibha Ramprakash](https://github.com/Vibha-Ramprakash/claude-video-effects), from the MIT version of that project. See [NOTICE.md](NOTICE.md) for every part.
