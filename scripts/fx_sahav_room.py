# ---------- SahavEffects · Room Motion pack (our own effects) ----------
# SahavEffects 83-86. The ROOM moves on its own on a trigger word while the speaker stays exactly the same size:
#   room-push to=0.93          the room pulls back a little, for a question
#   room-push to=1.03          a slight push before a key word
#   room-push to=1.45|1.04     a hard push that snaps back on the next word
#   room-card                  the room shrinks into a card and the speaker stands out of it
#   room-fall (melt=1)         the room falls away or melts
#   room-out                   the room leaves and words come in (57 name-wall is the full-screen version)
# Loaded into fx.py's globals after fx_sahav_grade.py. Everything moves the room through the person mask c.m:
# the room is rebuilt without the speaker (a clean plate: the room pixels seen so far + an inpaint where the speaker always stood),
# moved, the uncovered edges filled (blurred mirror, or dark), and the speaker is put back on top, untouched.
# Honest limits: the plate behind the speaker's body is an inpaint (soft), so very big pushes (>1.5x) show a soft halo
# around the speaker; a better cutout (--matte) helps.

ALIASES.update({'bg-push': 'room-push', 'background-push': 'room-push', 'bg-zoom': 'room-push', 'room-zoom': 'room-push',
                'background-zoom': 'room-push', 'bg-pull': 'room-push', 'room-pull': 'room-push', 'push-room': 'room-push',
                'bg-card': 'room-card', 'room-shrink': 'room-card', 'bg-shrink': 'room-card', 'pop-out-card': 'room-card',
                'bg-fall': 'room-fall', 'background-fall': 'room-fall', 'room-drop': 'room-fall', 'fall-away': 'room-fall',
                'bg-out': 'room-out', 'background-out': 'room-out', 'room-gone': 'room-out', 'bg-text': 'room-out',
                'room-out-text-in': 'room-out'})


def _rm_on(e, key, default='0'):
    return str(e.o.get(key, default)).lower() in ('1', 'true', 'yes', 'on')


def _rm_plate(c, e):
    """The room without the speaker, at this frame size. Pixels where the speaker is not get refreshed every frame; where the speaker always
    stood, a soft inpaint from the first frame. Returns (room, hole) where hole = dilated person area (0-1)."""
    u = c.W / 1080.0
    pad = max(3, int(float(e.o.get('pad', 22)) * u))
    hole = cv2.dilate((c.m > 0.06).astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * pad + 1, 2 * pad + 1)))
    hole = cv2.GaussianBlur(hole.astype(np.float32), (0, 0), pad * 0.5)
    key = ('plate', c.W, c.H)
    if key not in e.state:
        sw = 270; sh = int(round(c.H * sw / c.W))
        small = cv2.resize((np.clip(c.img, 0, 1) * 255).astype(np.uint8), (sw, sh), interpolation=cv2.INTER_AREA)
        hm = (cv2.resize(hole, (sw, sh)) > 0.2).astype(np.uint8) * 255
        inp = cv2.inpaint(small, hm, 6, cv2.INPAINT_TELEA)
        inp = cv2.GaussianBlur(inp, (0, 0), 2.2)
        e.state[key] = cv2.resize(inp, (c.W, c.H), interpolation=cv2.INTER_CUBIC).astype(np.float32) / 255.0
    plate = e.state[key]
    h3 = hole[..., None]
    plate[:] = plate * h3 + c.img * (1 - h3)          # refresh what we can see of the room
    return plate, hole


def _rm_warp(c, img, s, ax, ay, dx=0.0, dy=0.0, rot=0.0, fill='mirror', fill_dark=0.35):
    """Scale the room by s about (ax, ay), then shift (dx, dy) and rotate (deg). Uncovered edges: a blurred,
    darkened mirror of the room (fill='mirror'), or a dark colour (fill='dark' / an rgb tuple)."""
    M = cv2.getRotationMatrix2D((float(ax), float(ay)), float(rot), float(s)); M[0, 2] += dx; M[1, 2] += dy
    out = cv2.warpAffine(img, M, (c.W, c.H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    if s >= 1.0 and abs(dx) < 0.5 and abs(dy) < 0.5 and abs(rot) < 0.01: return out
    valid = cv2.warpAffine(np.ones((c.H, c.W), np.float32), M, (c.W, c.H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
    if valid.min() > 0.999: return out
    if fill == 'mirror':
        small = cv2.resize(out, (c.W // 12, c.H // 12), interpolation=cv2.INTER_AREA)
        back = cv2.GaussianBlur(cv2.resize(small, (c.W, c.H), interpolation=cv2.INTER_LINEAR), (0, 0), c.W / 90) * (1 - fill_dark)
    else:
        col = np.float32(fill if isinstance(fill, tuple) else (0.06, 0.06, 0.07))
        back = np.broadcast_to(col, out.shape)
    v = cv2.GaussianBlur(valid, (0, 0), max(1.0, c.W / 400))[..., None]
    return out * v + back * (1 - v)


def _rm_put_back(c, room, dx=0.0, dy=0.0):
    """The speaker goes back on top of the moved room, untouched (optionally shifted by dx, dy)."""
    me, m = c.img, c.m
    if abs(dx) > 0.3 or abs(dy) > 0.3:
        M = np.float32([[1, 0, dx], [0, 1, dy]])
        me = cv2.warpAffine(me, M, (c.W, c.H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        m = cv2.warpAffine(m, M, (c.W, c.H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
        c.fy += dy; c.fx += dx
    a = m[..., None]
    c.img = room * (1 - a) + me * a
    c.m = m


def _rm_anchor(c, e):
    """Where the room zooms from: the speaker's head (so the speaker never seems to move), fixed on the first frame."""
    if 'anchor' not in e.state:
        a = str(e.o.get('anchor', 'head')).lower()
        if a in ('center', 'centre', 'middle'): e.state['anchor'] = (c.W / 2, c.H / 2)
        elif a == 'chest': e.state['anchor'] = (c.fx, c.fy + c.fw * 1.6)
        elif ',' in a: x, y = a.split(','); e.state['anchor'] = (float(x) * c.W, float(y) * c.H)
        else: e.state['anchor'] = (c.fx, c.fy - c.fw * 0.15)
    return e.state['anchor']


def _rm_keys(e, default_to):
    """Keyframes: to=1.45|1.04 (room scale), at=video s per key, dur=s per key (moves 0.7 s, quick returns 0.2 s)."""
    tos = [float(x) for x in str(e.o.get('to', default_to)).split('|') if x.strip()]
    if 'at' in e.o: ats = _vsec(e, 'at', len(tos), [0.0] * len(tos))
    else: ats = [0.0] + [e.d * k / len(tos) for k in range(1, len(tos))]
    durs = [float(x) for x in str(e.o.get('dur', '')).split('|') if x.strip()]
    if not durs:
        durs = [(e.d if (len(tos) == 1 and 'at' not in e.o) else 0.7)]
        for k in range(1, len(tos)):
            durs.append(0.2 if abs(tos[k] - 1) < abs(tos[k - 1] - 1) else 0.6)  # going back toward 1 = a snap
    durs = (durs + [durs[-1]] * len(tos))[:len(tos)]
    return tos, ats, durs


def _rm_scale_at(e, lt, tos, ats, durs):
    s = 1.0
    for to, at, du in zip(tos, ats, durs):
        if lt < at: break
        p = clamp((lt - at) / max(0.04, du))
        k = ease_inout(p) if du >= 0.45 else ease_out(p)
        s = s + (to - s) * k
    return s


def _rm_hug(c, moved, reach=0.24):
    """Big pushes on a close-up: the patch where the speaker always stood (an inpaint) would be zoomed out beside the speaker as a
    soft smear. So near the speaker's outline the real room of this frame stays put and the pushed room takes over with
    distance (reach = 0-1 of the frame width). Reads as the room bending away from the speaker, not a smear."""
    keep = (c.m < 0.5).astype(np.uint8)
    d = cv2.distanceTransform(keep, cv2.DIST_L2, 5)
    w = np.clip(d / max(1.0, reach * c.W), 0, 1); w = w * w * (3 - 2 * w)
    w = cv2.GaussianBlur(w, (0, 0), max(1.0, c.W / 200))[..., None]
    return c.img * (1 - w) + moved * w


@effect('room-push', '[SahavEffects 83 Room Push] only the room behind you zooms in or out on a word (you stay the same size): to=1.45|1.04 at=..|..')
def fx_room_push(c, e):
    """to: room scale per key ('1.03' slight push, '0.93' pull back, '1.45|1.04' push in then snap back on the next word).
    at: video seconds per key (default: the window start; a single key without at = a slow move over the whole window).
    dur: seconds per key. anchor: head (default) / center / chest / 'x,y'. back=1: return to 1.0 over the last 0.25 s.
    blur: extra softness on the moving room (0-1, default 0.25 on fast moves). fill: mirror (default) / dark."""
    tos, ats, durs = _rm_keys(e, '1.06')
    s = _rm_scale_at(e, c.lt, tos, ats, durs)
    if _rm_on(e, 'back'): s = 1 + (s - 1) * clamp((e.d - c.lt) / 0.25)
    if abs(s - 1) < 0.002: return
    ax, ay = _rm_anchor(c, e)
    room, _ = _rm_plate(c, e)
    moved = _rm_warp(c, room, s, ax, ay, fill=('dark' if e.o.get('fill') == 'dark' else 'mirror'))
    hug = e.o.get('hug', 'auto')
    if (str(hug) == 'auto' and max(tos) > 1.15) or _rm_on(e, 'hug', '0'):
        moved = _rm_hug(c, moved, float(e.o.get('reach', 0.24)))
    # motion softness on fast moves (the room is soft while it moves)
    ds = abs(_rm_scale_at(e, c.lt + 1.0 / max(1.0, c.fps), tos, ats, durs) - s)
    bk = float(e.o.get('blur', 0.25)) * clamp(ds * 60)
    if bk > 0.02: moved = cv2.GaussianBlur(moved, (0, 0), max(0.5, bk * c.W / 160))
    _rm_put_back(c, moved)


@effect('room-card', '[SahavEffects 84 Room Card] the room shrinks into an outlined card while you stay full size and pop out of its top ("stands out")')
def fx_room_card(c, e):
    """at: video s the room shrinks (default: start), back: video s it grows back (default: 0.15 s before the end; back=0 holds),
    scale (0.68), top: card top edge = 'neck' (default: just under your chin, so your head breaks out) or 0-1 of the frame,
    dim (0.55: how dark the blurred room outside the card is), label / text / text_at: small label + rising word under the card."""
    u = c.W / 1080.0
    t0 = _vsec(e, 'at', 1, [0.0])[0]
    tb = None if str(e.o.get('back', '')) in ('0', 'no') else (_vsec(e, 'back', 1, [e.d - 0.15])[0])
    k = ease_out((c.lt - t0) / 0.28) if c.lt >= t0 else 0.0
    if tb is not None and c.lt >= tb: k *= 1 - ease_inout((c.lt - tb) / 0.15)
    if k <= 0.001: return
    room, _ = _rm_plate(c, e)
    s = 1 - (1 - float(e.o.get('scale', 0.68))) * k
    if 'card' not in e.state:
        fit = str(e.o.get('fit', 'auto')).lower()
        if fit == 'auto': fit = 'head' if c.fw > c.W * 0.2 else 'chest'
        if fit == 'head':
            # close-up: the speaker's body fills the lower frame, so a card behind the speaker's chest would be hidden. The card frames
            # the speaker's head instead (top and sides show around it) and the speaker's shoulders break out of its bottom.
            ax, ay = c.fx, c.fy - c.fw * 0.1
            top = e.o.get('top', 'none')
        else:
            ax, ay = c.fx, c.fy + c.fw * 1.4                               # wide/mid shot: zoom from the speaker's chest
            top = e.o.get('top', 'neck')
        ty = (c.fy + c.fw * 0.75) if str(top) == 'neck' else (-1.0 if str(top) == 'none' else float(top) * c.H)
        e.state['card'] = (ax, ay, ty, fit)
    ax, ay, ty, fit = e.state['card']
    if 'scale' not in e.o and fit == 'head':
        s = 1 - (1 - 0.6) * k
    inner = _rm_warp(c, room, s, ax, ay, fill='mirror')
    # card rect = the shrunk frame, its top cut down to the neck line so the speaker's head stands out of it
    x0 = ax - ax * s; x1 = ax + (c.W - ax) * s; y0f = ay - ay * s; y1 = ay + (c.H - ay) * s
    y0 = y0f + (max(y0f, ty) - y0f) * k
    small = cv2.resize(room, (c.W // 14, c.H // 14), interpolation=cv2.INTER_AREA)
    outside = cv2.GaussianBlur(cv2.resize(small, (c.W, c.H), interpolation=cv2.INTER_LINEAR), (0, 0), 10) * (1 - float(e.o.get('dim', 0.68 if fit == 'head' else 0.55)) * k)
    rr = c.W * 0.035 * k + 1
    cm = Image.new('L', (c.W, c.H), 0)
    ImageDraw.Draw(cm).rounded_rectangle([int(x0), int(y0), int(x1), int(y1)], int(rr), fill=255)
    cmask = (np.asarray(cm, np.float32) / 255.0)[..., None]
    bg = outside * (1 - cmask) + inner * cmask
    _rm_put_back(c, bg)
    ol = Image.new('RGBA', (c.W, c.H), (0, 0, 0, 0))
    ImageDraw.Draw(ol).rounded_rectangle([int(x0) - 2, int(y0) - 2, int(x1) + 2, int(y1) + 2], int(rr + 2),
                                         outline=(235, 238, 245, int(200 * k)), width=max(2, int(4 * u)))
    comp(c, ol, 0, 0, behind=True)      # the outline passes behind the speaker where the speaker breaks out
    lab = e.o.get('label'); word = e.o.get('text')
    by = min(c.H * 0.86, y1 + 20 * u)
    if lab:
        li = cached(e, 'lab', lambda: fab_label(lab, 27 * u))
        comp(c, li, c.W * 0.075, by, k * clamp((c.lt - t0 - 0.1) / 0.2))
    if word:
        wt = _vsec(e, 'text_at', 1, [t0 + 0.45])[0]; wk = clamp((c.lt - wt) / 0.3)
        if wk > 0:
            wi = cached(e, 'word', lambda: fab_line(_parse_line(word, 0, 1, True), 96 * u))
            comp(c, _blur(wi, (1 - wk) * 14 * u), c.W * 0.06, by + 34 * u + (1 - ease_out(wk)) * 60 * u, k * wk)


@effect('room-fall', '[SahavEffects 85 Room Fall] the room drops away behind you like it is falling (slop / collapse); you sink less or not at all')
def fx_room_fall(c, e):
    """at: video s the fall starts (default: start), dur (0.32), drop: how far the room falls, 0-1 of the frame height
    (0.12 = a small slump; 1.1 = falls right out of frame), tilt (deg, 3), sink: how much you fall with it
    (0 = you stay, 0.5 = half), melt=1: the room (not you) also ripples like 59 Melt,
    fill: dark (default) / mirror for the gap it leaves at the top. hold=0: the room comes back at the end."""
    t0 = _vsec(e, 'at', 1, [0.0])[0]; du = float(e.o.get('dur', 0.32))
    if c.lt < t0: return
    p = clamp((c.lt - t0) / du); g = p * p                       # gravity: slow start, fast finish
    if not _rm_on(e, 'hold', '1'): g *= clamp((e.d - c.lt) / 0.2)
    drop = float(e.o.get('drop', 0.12)) * c.H * g
    rot = float(e.o.get('tilt', 3.0)) * g * (1 if c.fx < c.W / 2 else -1)
    sc = 1 - 0.04 * g
    room, _ = _rm_plate(c, e)
    fill = 'mirror' if e.o.get('fill') == 'mirror' else ('dark' if 'fill' not in e.o or e.o.get('fill') == 'dark' else rgb(e.o.get('fill'), (16, 16, 18)))
    if isinstance(fill, tuple): fill = tuple(v / 255.0 for v in fill)
    moved = _rm_warp(c, room, sc, c.W / 2, c.H, dy=drop, rot=rot, fill=fill)
    v = 2 * p * float(e.o.get('drop', 0.12)) * c.H / max(du, 0.05) / max(1.0, c.fps)   # px per frame
    if v > 2 and p < 1:                                            # vertical motion blur while it falls
        kl = int(min(v, c.H * 0.06)) | 1; ker = np.zeros((kl, 1), np.float32); ker[:] = 1.0 / kl
        moved = cv2.filter2D(moved, -1, ker)
    if _rm_on(e, 'melt'):                                          # ripples the ROOM only; the speaker stays solid
        amp = float(e.o.get('amp', 0.03)) * c.W * ease_inout(clamp((c.lt - t0 + 0.15) / (du + 0.15))) ** 1.2
        if amp > 0.3:
            xx, yy = grid(c); t = c.lt
            dx = amp * np.sin(yy / (c.H * 0.045) + t * 9) + amp * 0.5 * np.sin(yy / (c.H * 0.013) - t * 14)
            dy = amp * 0.7 * np.sin(xx / (c.W * 0.06) + t * 7)
            mx, my = (xx + dx).astype(np.float32), (yy + dy).astype(np.float32)
            moved = cv2.remap(moved, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    _rm_put_back(c, moved, dy=drop * float(e.o.get('sink', 0.0)))


class _RmSub:
    """A small stand-in effect so room-out can draw a name wall behind you from its own clock."""
    def __init__(self, e, t0, o):
        self.name = 'name-wall'; self.start = e.start + t0; self.end = e.end; self.d = max(0.05, e.d - t0)
        self.o = o; self.state = e.state.setdefault('sub', {}); self.cards = []


@effect('room-out', '[SahavEffects 86 Room Out] the room leaves on a word (falls / fades / shrinks / blurs away) and new text comes in behind you')
def fx_room_out(c, e):
    """at: video s the room starts to leave (default: start), out: fall (default) / fade / shrink / blur, dur (0.35),
    bg: what is left (dark default, 'white', or an rgb/#hex), text: the words that come in behind you ('~word~' = accent),
    style: word (one big two-tone line behind your head, default) / wall (rows of the words like 57 Name Wall),
    text_at: video s the text lands (default: halfway through the exit), back: video s the room comes back (optional)."""
    u = c.W / 1080.0
    t0 = _vsec(e, 'at', 1, [0.0])[0]; du = float(e.o.get('dur', 0.35)); mode = str(e.o.get('out', 'fall')).lower()
    p = clamp((c.lt - t0) / du) if c.lt >= t0 else 0.0
    if 'back' in e.o:
        tb = _vsec(e, 'back', 1, [e.d])[0]
        if c.lt >= tb: p = min(p, 1 - ease_inout((c.lt - tb) / 0.25))
    bgname = str(e.o.get('bg', 'dark')).lower()
    bgc = (0.96, 0.95, 0.93) if bgname == 'white' else (0.055, 0.055, 0.065) if bgname == 'dark' else tuple(v / 255.0 for v in rgb(e.o.get('bg'), (14, 14, 17)))
    if p > 0:
        room, _ = _rm_plate(c, e)
        base = np.broadcast_to(np.float32(bgc), room.shape)
        if mode == 'fade':
            k = ease_inout(p); moved = room * (1 - k) + base * k
        elif mode == 'shrink':
            ax, ay = _rm_anchor(c, e); s = max(0.02, 1 - ease_inout(p))
            moved = _rm_warp(c, room, s, ax, ay, fill=bgc); moved = moved * (1 - p * 0.3) + base * (p * 0.3)
        elif mode == 'blur':
            k = ease_inout(p); moved = cv2.GaussianBlur(room, (0, 0), 1 + k * c.W / 30) * (1 - k) + base * k
        else:   # fall
            g = p * p; moved = _rm_warp(c, room, 1 - 0.05 * g, c.W / 2, c.H, dy=g * 1.08 * c.H,
                                        rot=4 * g * (1 if c.fx < c.W / 2 else -1), fill=bgc)
        _rm_put_back(c, moved)
    txt = e.o.get('text')
    if not txt: return
    tt = _vsec(e, 'text_at', 1, [t0 + du * 0.5])[0]
    if c.lt < tt: return
    style = str(e.o.get('style', 'word')).lower()
    if style == 'wall':
        sub = e.state.get('subfx') or _RmSub(e, tt, {'text': str(txt).replace('~', ''), 'dim': e.o.get('dim', '0'), 'rows': e.o.get('rows', 7)})
        e.state['subfx'] = sub
        lt = c.lt; c.lt = lt - tt
        try: fx_name_wall(c, sub)
        finally: c.lt = lt
        return
    wk = clamp((c.lt - tt) / 0.3)
    line = str(txt).split('|')[0]
    size = float(e.o.get('size', 1.0)) * 150 * u
    wi = cached(e, ('word', line), lambda: fab_line(_parse_line(line, 0, 1, True), size))
    if wi.width > c.W * 0.92:
        sc = c.W * 0.92 / wi.width
        wi = cached(e, ('wordfit', line), lambda: wi.resize((int(wi.width * sc), int(wi.height * sc)), Image.LANCZOS))
    y = float(e.o['y']) * c.H if 'y' in e.o else c.fy - c.fw * 1.25 - wi.height * 0.55     # head height, tucked behind the hair
    comp(c, _blur(wi, (1 - wk) * 16 * u), (c.W - wi.width) / 2, y + (1 - ease_out(wk)) * 30 * u, wk, behind=True)
    sub = str(txt).split('|')[1] if '|' in str(txt) else None
    if sub:
        sk = clamp((c.lt - tt - 0.25) / 0.3)
        if sk > 0:
            si = cached(e, ('sub', sub), lambda: fab_label(sub, 30 * u))
            comp(c, si, (c.W - si.width) / 2, y - 46 * u, sk, behind=True)


if 'SFX_CUES_FN' in globals():
    SFX_CUES_FN.update({'room-push': _cues_simple('whoosh', 0.25, 'at'), 'room-card': _cues_simple('whoosh', 0.3, 'at'),
                        'room-fall': _cues_simple('whoosh', 0.4, 'at'), 'room-out': _cues_simple('whoosh', 0.4, 'at')})
