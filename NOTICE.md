# Who made what

| Part | Author | Licence |
|---|---|---|
| `scripts/fx_builds.py`, `scripts/fx_sahav*.py`, `docs/EFFECTS.md`, `README.md`, `SKILL.md`, `scripts/setup.ps1` | Sahav | MIT, `LICENSE` |
| `scripts/fx.py` (the engine and effects 1-51), `scripts/words.py`, `scripts/setup.sh` | Vibha Ramprakash, [claude-video-effects](https://github.com/Vibha-Ramprakash/claude-video-effects) | MIT, `licenses/claude-video-effects-MIT.txt` |
| Fonts in `fonts/` | Listed in the text file beside each font | SIL OFL 1.1; Permanent Marker is Apache-2.0 |
| Models in `models/` | OpenCV Zoo and Google MediaPipe | MIT and Apache-2.0, `models/NOTICE.md` |

The engine is a copy of the last MIT version, from before 28 November 2026. Vibha's project has used a non-commercial licence since then, so do not copy newer files from it into this repo.

Sahav changed `scripts/fx.py`: it loads the SahavEffects packs, scales text for 4K, and has extra options such as outline, width, colour and position on a few effects. The other two files are unchanged.
