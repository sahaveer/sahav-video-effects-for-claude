---
name: sahav-video-effects-for-claude
description: Add SahavEffects to a talking-head video - room mood, swap, push, card and fall, hand-tracked marker, tags and cards, key words, polls, chat prompts, stickers and the Bachi character. Use when the user names one of these effects or wants effects that react to their face, hands or room.
---

# Sahav Video Effects for Claude

Paths are relative to this folder. On Windows, use `.venv\Scripts\python.exe` in place of `.venv/bin/python`.

1. First run: `bash scripts/setup.sh`, or `scripts/setup.ps1` on Windows. It prints `READY`.
2. Read [docs/EFFECTS.md](docs/EFFECTS.md) and suggest effects that suit what is said. Let the user choose.
3. Find the timing. `.venv/bin/python scripts/words.py VIDEO` gives word times. The first run installs `faster-whisper` into `.venv`, so ask the user first. Most effects look best for 1.5 to 4 seconds.
4. Write a plan file next to the video and check pictures first:
   `.venv/bin/python scripts/fx.py --plan plan.json VIDEO check.png --still 4.5,9`
5. After the user agrees, render: `.venv/bin/python scripts/fx.py --plan plan.json VIDEO OUT.mp4`

Never invent quotes, reviews, prompts or numbers for the screen. Never overwrite the user's original video. Keep the Sahav and Vibha credits in this folder.
