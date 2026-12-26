# SahavEffects list

36 effects by Sahav. Use the name in the second column with `scripts/fx.py`. Times in options are seconds in the video.

| # | Name | What it does |
|---|---|---|
| 52 | `pop-sticker` | a puff of smoke pops a tilted sticker beside your chin (text="LABEL\|Value", style=light\|accent, side=left\|right) |
| 53 | `post-card` | Split: you in a card below, a social post above types in, the name is highlighted, the counts tick up |
| 54 | `ui-mock` | Split: an app screen acts out your words - a cursor picks a template, a token flies to the tool, the canvas fills |
| 55 | `mascot` | our pixel buddy Bachi walks, hops, waves, winks, holds a flag or presses a button (do="enter:0,wave:1,wink:2") |
| 56 | `key-words` | Key Words: a tiny label + big two-tone key words that blur in on their words (no captions) |
| 57 | `name-wall` | rows of a name drift behind you on a dark frame and swap on the next name (text="FIRST\|NAME", swap="NEXT\|NAME") |
| 58 | `word-texture` | a wall of one tiny word ("edit edit edit") fills the room behind you |
| 59 | `melt` | the whole frame ripples like liquid, as if it melts ("slop", "mess") |
| 60 | `stand-out` | your shot shrinks into an outlined card on a dark blurred room ("stands out") |
| 61 | `whip-flare` | whip blur into a black frame with a small light flare, then the next shot blurs into focus |
| 62 | `chat-prompt` | a chat window born between your hands flies to full screen, a slash menu opens and your real prompt types |
| 63 | `poll` | an Instagram-style poll sticker pops, a touch dot taps your pick (text="Question?\|Option A\|Option B") |
| 64 | `carousel-phone` | a tilted phone slides up with your carousel swiping slide to slide; the label column flips to the right |
| 65 | `views-jump` | this reel with its views -> an arrow draws -> that reel, the big number blurs in (REAL numbers only) |
| 66 | `studio-panel` | your shot drops into a dark app window: a checklist ticks one by one while a playhead runs the timeline |
| 67 | `follow-card` | a profile card pops, Follow flips to Following, "follow me" rises from behind it, a tilted handle tag lands |
| 68 | `comment-box` | an Instagram comments sheet above your head types your word, posts it, gets a heart and your reply (look=light: light bar) |
| 69 | `air-marker` | a red marker stroke circles a word above you, following your raised fingertip (else an auto circle) |
| 70 | `screen-dive` | a phone appears in your hand, the camera dives into its screen and the screen clip becomes full frame |
| 71 | `finger-tags` | "step 1 / step 2 / step 3" pills pinned to each raised fingertip on thin leader lines |
| 72 | `face-lock` | the room goes dark and a photo card flashes your other clips, your face locked to one spot |
| 73 | `glass-swipe` | a B-roll is wiped away by a bright glass line sweeping across with your hand, revealing you |
| 74 | `hand-frame` | a magnifying glass rectangle stretched between your two pinching hands |
| 75 | `pocket-proof` | a REAL proof card appears on your raised hand, then you throw it off screen |
| 76 | `clap-wave` | on your clap a circle bursts out behind you revealing a wall of your reel covers |
| 77 | `ball-toss` | a paper ball flies up from your hand and the camera follows it into a white flash |
| 78 | `rewind` | the video plays backwards fast with ghosting and RGB split, back to the second you choose |
| 79 | `list-title` | a fixed list title ("10 new video effects") on top + a small "01 name" index label that swaps per item |
| 80 | `room-mood` | your real room repainted behind you into a mood (plum cove, library, dusk, amber, blue hour, neon); you stay natural |
| 81 | `room-swap` | a new room behind you (built-in dark warm rooms or any photo), parallax with your head, you relit to match |
| 82 | `hair-flash` | your hair flashes deep red for ~0.1 s on cue (just before each new caption card); face and room stay natural |
| 83 | `room-push` | only the room behind you zooms in or out on a word (you stay the same size): to=1.45\|1.04 at=..\|.. |
| 84 | `room-card` | the room shrinks into an outlined card while you stay full size and pop out of its top ("stands out") |
| 85 | `room-fall` | the room drops away behind you like it is falling (slop / collapse); you sink less or not at all |
| 86 | `room-out` | the room leaves on a word (falls / fades / shrinks / blurs away) and new text comes in behind you |
| 87 | `head-pop` | you in a card or corner box, the top of your head sticking out above its edge |

`comment-box` is Vibha's effect 12; SahavEffects adds the `look=light` version.

## Options

Give options as `--opt key=value`, or as keys in a plan file.

- **`key-words`**: text: lines with '|', '~word~' = accent, '^LINE' = small caps line. label: caps label. at: video seconds per line. Options: strike (video s, or 1 = after the last word), look=glass (first line frosted), dark=1 (darken the frame), defocus=1 (you go out of focus behind the words), kicker (small caps above the first word), rise=1 (first line starts behind your head, then rises to its slot), fan=1 (3 of your reel covers fan out on the right), align=right (column on the right), y (0-1 top of the block), size (scale), front=1 (words in front of you).
- **`whip-flare`**: at = video second where the black frame lands (default: middle of the window), dur = length (default 0.55 s).
- **`chat-prompt`**: text = the speaker's real prompt, cmd = the slash command (default /effects), menu = 'cmd::desc|...', status = 'a|b', fly_at = video second it fills the screen (default 0.45 s in), attach = folder chip, title, crumb.
- **`carousel-phone`**: images = folder of the real carousel slides (else frames of the video), handle, every (s per slide), text = right column lines ('^SMALL CAPS' lines allowed), label, at = video seconds per line.
- **`views-jump`**: from / to = the real view counts, images = folder with the two real covers (else frames of the video), labels = 'THIS|THAT', at = video seconds of 'this' and 'that'.
- **`studio-panel`**: text = checklist items with '|', ticks = video seconds per item (else spread over the effect), title.
- **`follow-card`**: name, handle, at = video second of the tap, words = the two-tone words (default 'follow me'), label, tag=0 to hide the tag. scale = size multiplier (default 1; ~0.6 for 16:9, where the 9:16 sizes cover the face), y = card centre as a fraction of height.
- **`air-marker`**: text ('the ~hook~', ~word~ = yellow), at (video s the stroke starts), dur (stroke length, 1.1 s), path (auto | finger | circle), color (hex, default marker red), size, y (0-1, word centre).
- **`screen-dive`**: clip (a video for the screen) or images (folder); at (video s the dive starts, default 45%), dive (0.3 s), side (left/right, used when no hand is seen), size (phone width, 0.26 of the frame), tilt (deg).
- **`finger-tags`**: text (tags with |, default 'step 1|step 2|step 3'), at (video s per tag; default: as each finger comes up), size, color (number colour).
- **`face-lock`**: images (folder of the speaker's other clips / photos: real ones; else frames of this video), every (s per photo, default 2 frames), y (card centre, 0.33), size (card width, 0.5), face (face width in the card, 0.34).
- **`glass-swipe`**: clip or images (the B-roll), at (video s the wipe starts, default 45%), dur (0.45 s), dir (ltr / rtl), slant (deg, 10).
- **`hand-frame`**: zoom (inside the glass, 1.3), size (auto-lens size when no two hands are seen), path (auto | hands | lens).
- **`pocket-proof`**: images (folder with the REAL proof screenshot: a result, a payout, a review; never invented), at (video s it appears, default 25%), throw (video s it flies off, default 0.35 s before the end), size (card width, 0.3), tilt.
- **`clap-wave`**: images (folder of the speaker's real reel covers; else frames of this video), at (video s of the clap; default: the frame the speaker's hands meet, else 30%), cols (4), speed (drift).
- **`ball-toss`**: at (video s of the toss, default 5%), up (rise time, 0.55 s), dive (camera follow, 0.25 s), flash (white fade-out, 0.25 s). Put it across a cut: the next shot comes out of the white.
- **`rewind`**: from (video s to land on, default 0), src (a rendered pass to rewind THROUGH its effects; default the input), icon=1 (a small rewind mark top-left), split (RGB split strength, 1).
- **`list-title`**: title (lines with |, ~word~ = yellow; default '~10~ new video effects|claude can create'), items ('01 air marker|02 ...'), at (video s per item), y (label height, 0-1; default under the chest), title_y (0.04), size, notitle=1.
- **`room-push`**: to: room scale per key ('1.03' slight push, '0.93' pull back, '1.45|1.04' push in then snap back on the next word). at: video seconds per key (default: the window start; a single key without at = a slow move over the whole window). dur: seconds per key. anchor: head (default) / center / chest / 'x,y'. back=1: return to 1.0 over the last 0.25 s. blur: extra softness on the moving room (0-1, default 0.25 on fast moves). fill: mirror (default) / dark.
- **`room-card`**: at: video s the room shrinks (default: start), back: video s it grows back (default: 0.15 s before the end; back=0 holds), scale (0.68), top: card top edge = 'neck' (default: just under your chin, so your head breaks out) or 0-1 of the frame, dim (0.55: how dark the blurred room outside the card is), label / text / text_at: small label + rising word under the card.
- **`room-fall`**: at: video s the fall starts (default: start), dur (0.32), drop: how far the room falls, 0-1 of the frame height (0.12 = a small slump; 1.1 = falls right out of frame), tilt (deg, 3), sink: how much you fall with it (0 = you stay, 0.5 = half), melt=1: the room (not you) also ripples like 59 Melt, fill: dark (default) / mirror for the gap it leaves at the top. hold=0: the room comes back at the end.
- **`room-out`**: at: video s the room starts to leave (default: start), out: fall (default) / fade / shrink / blur, dur (0.35), bg: what is left (dark default, 'white', or an rgb/#hex), text: the words that come in behind you ('~word~' = accent), style: word (one big two-tone line behind your head, default) / wall (rows of the words like 57 Name Wall), text_at: video s the text lands (default: halfway through the exit), back: video s the room comes back (optional).

`head-pop`, `pop-sticker`, `post-card`, `ui-mock` and `mascot` are described at the top of `fx_sahav_pip.py` and `fx_builds.py`.
