# ---------- SahavEffects · Room Grade pack (our own effects) ----------
# SahavEffects 80-81. The room changes behind the speaker; the speaker stays natural, a touch darker and warmer.
# Loaded into fx.py's globals after fx_sahav_gestures.py. Everything is background-only through the person mask c.m.
#   room-mood   80  the speaker's REAL room repainted behind the speaker into a mood (plum cove, library, dusk window, amber, blue hour,
#                   neon), with light pools, cove glow and a matching warm relight on the speaker; switches look on cue words
#   room-swap   81  a NEW room behind the speaker: a defocused room plate (built-in or any photo / AI still) replaces the
#                   background, parallax with the speaker's head, and the speaker is relit to match the plate (tint, rim, light wrap)
# Honest naming: room-mood is a grade of the speaker's own room; room-swap is a still plate. Neither is a new 3D room.

ALIASES.update({'roommood': 'room-mood', 'room-grade': 'room-mood', 'room-colour': 'room-mood', 'room-color': 'room-mood',
                'wall-grade': 'room-mood', 'bg-grade': 'room-mood', 'mood-room': 'room-mood',
                'roomswap': 'room-swap', 'new-room': 'room-swap', 'bg-swap': 'room-swap', 'background-swap': 'room-swap',
                'swap-room': 'room-swap', 'virtual-room': 'room-swap'})

# Target wall patch means (0-1): 0.27-0.36 R, 0.20-0.28 G, 0.17-0.25 B.
# wall = paint colour, expo = how much of the speaker's wall brightness is kept, sat = how much of the room's own colour stays,
# cove/pool/window = light colours, sub = warm tint + exposure on the speaker, vig = vignette.
ROOM_LOOKS = {
    'plum-cove': dict(wall=(0.33, 0.21, 0.23), sat=0.22, cove=(1.0, 0.60, 0.26), cove_k=0.55, pool=(1.0, 0.62, 0.30), pool_k=0.45,
                      window=None, sub=(1.05, 0.98, 0.90), sub_e=0.88, rim=(1.0, 0.66, 0.36), vig=0.42),
    'library':   dict(wall=(0.27, 0.18, 0.12), sat=0.25, cove=(1.0, 0.66, 0.30), cove_k=0.25, pool=(1.0, 0.64, 0.28), pool_k=0.55,
                      shelves=True, window=None, sub=(1.05, 0.98, 0.89), sub_e=0.88, rim=(1.0, 0.70, 0.38), vig=0.45),
    'dusk':      dict(wall=(0.22, 0.15, 0.18), sat=0.18, cove=(1.0, 0.55, 0.30), cove_k=0.18, pool=(1.0, 0.55, 0.25), pool_k=0.25,
                      window=((1.0, 0.48, 0.16), (0.78, 0.25, 0.42), (0.22, 0.20, 0.45)), sub=(1.06, 0.96, 0.90), sub_e=0.86,
                      rim=(1.0, 0.52, 0.25), vig=0.40),
    'amber':     dict(wall=(0.34, 0.24, 0.16), sat=0.30, cove=(1.0, 0.72, 0.40), cove_k=0.45, pool=(1.0, 0.70, 0.36), pool_k=0.35,
                      sconces=True, window=None, sub=(1.04, 0.99, 0.92), sub_e=0.92, rim=(1.0, 0.76, 0.46), vig=0.35),
    'blue-hour': dict(wall=(0.17, 0.17, 0.25), sat=0.15, cove=(0.55, 0.62, 1.0), cove_k=0.20, pool=(1.0, 0.62, 0.30), pool_k=0.50,
                      window=None, sub=(1.0, 0.98, 0.97), sub_e=0.88, rim=(0.62, 0.72, 1.0), vig=0.45),
    'neon':      dict(wall=(0.12, 0.09, 0.18), sat=0.10, cove=(1.0, 0.25, 0.70), cove_k=0.45, pool=(0.20, 0.85, 1.0), pool_k=0.40,
                      window=None, sub=(1.0, 0.96, 1.0), sub_e=0.86, rim=(1.0, 0.35, 0.75), vig=0.45),
}
ROOM_ALIASES = {'plum': 'plum-cove', 'cove': 'plum-cove', 'books': 'library', 'shelves': 'library', 'sunset': 'dusk',
                'window': 'dusk', 'warm': 'amber', 'wood': 'amber', 'blue': 'blue-hour', 'night': 'blue-hour'}
_LUM = np.float32([0.299, 0.587, 0.114])


def _room_look(name):
    n = str(name).strip().lower()
    return ROOM_ALIASES.get(n, n) if ROOM_ALIASES.get(n, n) in ROOM_LOOKS else 'plum-cove'


def _room_seq(c, e, key='looks', default='plum-cove'):
    """Which look (or plate) is on now. `looks=plum-cove|dusk|library` + `at=12.3|15.0` (video seconds, the cue words)
    switches hard on each cue. Without `at` the looks split the window evenly."""
    seq = [s for s in str(e.o.get(key, e.o.get('look', e.o.get('plate', default)))).split('|') if s.strip()] or [default]
    if e.o.get('at'):
        cues = [float(x) - e.start for x in str(e.o['at']).split('|') if x.strip()]
    else:
        cues = [e.d * k / len(seq) for k in range(1, len(seq))]
    k = sum(1 for q in cues if c.lt >= q)
    since = c.lt - (cues[k - 1] if k else 0.0)
    return seq[min(k, len(seq) - 1)].strip(), k, since


def _room_side(c, e):
    """Lamp / window side = the emptier side of the frame, chosen once per effect so the light never jumps."""
    if 'side' not in e.state:
        s = str(e.o.get('side', 'auto')).lower()
        e.state['side'] = 1 if s in ('right', 'r') else -1 if s in ('left', 'l') else (1 if c.fx < c.W / 2 else -1)
    return e.state['side']


def _room_fields(c, e, side):
    """Static light shapes for this frame size (cached): cove band, shelf strips, sconces, window gradient, vignette."""
    key = ('fields', c.W, c.H, side)
    if key in e.state: return e.state[key]
    H, W = c.H, c.W
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    y = yy / H; x = xx / W
    cy = float(e.o.get('cove_y', 0.14))
    cove = np.exp(-((y - cy) / 0.018) ** 2) * 0.9 + np.exp(-np.clip(y - cy, 0, None) / 0.22) * (y > cy - 0.01) * 0.55
    cove *= 0.75 + 0.25 * np.cos((x - 0.5) * 1.4)
    sx = 0.5 + side * 0.36                                  # shelf / sconce column on the emptier side
    shelves = np.zeros_like(x)
    for r in range(6):                                      # warm strip under each shelf, defocused
        ry = 0.24 + r * 0.085
        shelves += np.exp(-((y - ry) / 0.010) ** 2) * np.exp(-((x - sx) / 0.11) ** 4) * (0.8 + 0.2 * ((r * 37) % 5) / 4)
    shelves = cv2.GaussianBlur(shelves, (0, 0), W * 0.012)
    shelves = shelves / max(1e-4, shelves.max())
    sconces = np.zeros_like(x)
    for sxx in (0.5 - 0.40, 0.5 + 0.40):                    # two wall-wash sconces, light fans downward
        d = np.clip(y - 0.20, 0, None)
        sconces += np.exp(-((x - sxx) / (0.03 + d * 0.35)) ** 2) * np.exp(-d / 0.28) * (y > 0.17)
    sconces = cv2.GaussianBlur(sconces, (0, 0), W * 0.01)
    win = np.exp(-(np.clip(np.abs(x - (0.5 + side * 0.40)) - 0.12, 0, None) / 0.07) ** 2) * \
        np.exp(-(np.clip(np.abs(y - 0.33) - 0.18, 0, None) / 0.06) ** 2)
    vg = np.clip(((x - 0.5) / 0.75) ** 2 + ((y - 0.47) / 0.72) ** 2, 0, 1)
    f = dict(y=y, cove=cove.astype(np.float32), shelves=shelves.astype(np.float32), sconces=sconces.astype(np.float32),
             win=win.astype(np.float32), vg=vg.astype(np.float32))
    e.state[key] = f
    return f


def _pool(c, cx, cy, sx, sy):
    """Soft light pool, computed at quarter size for speed."""
    h, w = c.H // 4, c.W // 4
    yy, xx = np.ogrid[0:h, 0:w]
    g = np.exp(-(((xx * 4 - cx) / sx) ** 2 + ((yy * 4 - cy) / sy) ** 2)).astype(np.float32)
    return cv2.resize(g, (c.W, c.H), interpolation=cv2.INTER_LINEAR)


def _relight_subject(c, x, L, bg_new, side, k, rim_k=0.55):
    """The speaker: warm tint + exposure from the look, a rim of the room's light on the lamp side, light wrap from the new
    background, and spill suppression on the mask edge so no cream halo survives around the hair."""
    # the selfie mask is soft and wide; a bright cream wall inside its soft edge reads as a pale halo once the room
    # goes dark, so composite on a tightened mask
    m = np.clip((c.m - 0.32) / 0.48, 0, 1)
    m = cv2.GaussianBlur(m, (0, 0), max(1.0, c.W * 0.0015))
    sub = np.clip(x * np.float32(L['sub']) * L['sub_e'], 0, 1)
    sub = np.clip(0.5 + (sub - 0.5) * 1.05, 0, 1)
    # edge band (hair / shoulders) and the side facing the light
    edge = cv2.GaussianBlur(m, (0, 0), max(2.0, c.W * 0.006))
    band = np.clip(m - cv2.erode(m, np.ones((7, 7), np.uint8), iterations=2), 0, 1)
    band = cv2.GaussianBlur(band, (0, 0), max(2.0, c.W * 0.004))
    xs = np.linspace(-1, 1, c.W, dtype=np.float32)[None, :] * side
    facing = np.clip(0.35 + 0.65 * xs, 0, 1)
    sub = sub + band[..., None] * facing[..., None] * np.float32(L['rim']) * rim_k * 0.45
    # light wrap: the new room's colour bleeds a little onto the speaker's outline
    wrap = cv2.GaussianBlur(bg_new, (0, 0), max(3.0, c.W * 0.012))
    w = (4 * edge * (1 - edge))[..., None]
    sub = sub * (1 - 0.6 * w) + wrap * 0.6 * w
    out = bg_new * (1 - m[..., None]) + sub * m[..., None]
    c._cut_m = m
    return x * (1 - k) + out * k


def _cut_line(m, thick):
    """Thin line exactly on the cutout edge (mask 0.5), as a 0-1 float image."""
    cs, _ = cv2.findContours((m > 0.5).astype(np.uint8), cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)
    line = np.zeros(m.shape, np.uint8)
    cv2.drawContours(line, [q for q in cs if len(q) > 20], -1, 255, thick, cv2.LINE_AA)
    return line.astype(np.float32) / 255.0


def _outline(c, img, m):
    """outline=green (or any colour name / r,g,b): a thin line on the edge of THE SPEAKER'S cutout, so we can see where the
    cutout fails (debug). Later the same band can be filled with the room."""
    o = str(getattr(c, '_fx_outline', '') or '').lower()
    if not o or o in ('0', 'no', 'off'): return
    col = {'green': (0.0, 1.0, 0.25), 'red': (1.0, 0.1, 0.1), 'magenta': (1.0, 0.0, 1.0)}.get(o)
    if col is None:
        try: col = tuple(float(v) / 255 for v in o.split(','))
        except Exception: col = (0.0, 1.0, 0.25)
    a = _cut_line(m, max(2, c.W // 360))[..., None]
    img[:] = img * (1 - a) + np.float32(col) * a


def _finish(c, img, L, f, k):
    """Halation on the warm practicals, gentle split tone, vignette, fine grain: glues the speaker and the room together."""
    hi = np.clip((img.max(axis=2) - 0.62) / 0.38, 0, 1)
    small = cv2.resize(hi, (c.W // 4, c.H // 4), interpolation=cv2.INTER_AREA)
    hal = cv2.resize(cv2.GaussianBlur(small, (0, 0), c.W * 0.008), (c.W, c.H))
    img = img + hal[..., None] * np.float32(L['cove']) * 0.10 * k
    img = img * (1 - L['vig'] * k * f['vg'])[..., None]
    rng = np.random.default_rng(int(c.t * 1000) & 0xFFFF)
    g = rng.standard_normal((c.H // 2, c.W // 2)).astype(np.float32)
    img = img + cv2.resize(g, (c.W, c.H), interpolation=cv2.INTER_NEAREST)[..., None] * 0.008 * k
    return np.clip(img, 0, 1)


def _switch_flash(c, e, since, k):
    """switch=flash: a 0.12 s warm flash on each cue (default 'cut' is a hard cut)."""
    if str(e.o.get('switch', 'cut')).lower() == 'flash' and since < 0.14 and k > 0:
        a = (1 - since / 0.14) * 0.55
        c.img = c.img * (1 - a) + np.float32([1.0, 0.92, 0.82]) * a


def _ramp(c, e):
    tin, tout = float(e.o.get('in', 0.0)), float(e.o.get('out', 0.0))
    a = clamp(c.lt / tin) if tin > 0 else 1.0
    b = clamp((e.d - c.lt) / tout) if tout > 0 else 1.0
    return a * b * float(e.o.get('strength', 1.0))


@effect('room-mood', '[SahavEffects 80 Room Mood] your real room repainted behind you into a mood (plum cove, library, dusk, amber, blue hour, neon); you stay natural')
def fx_room_mood(c, e):
    k = _ramp(c, e)
    if k <= 0: return
    name, idx, since = _room_seq(c, e)
    L = ROOM_LOOKS[_room_look(name)]
    side = _room_side(c, e)
    f = _room_fields(c, e, side)
    x = c.img; m = c.m
    lum = x @ _LUM
    bgw = (1 - m)
    # paint: keep the room's own shading (relative to its mean) and a little of its colour, in the look's wall colour
    mean = float((lum * bgw).sum() / max(1.0, bgw.sum()))
    rel = np.clip(lum / max(0.05, mean), 0, 6.0)
    rel = 1.6 * rel / (0.6 + rel)                       # soft knee: the speaker's bright LED strips stop at ~1.6x the wall
    chroma = (x - lum[..., None]) * L['sat']
    bg = np.float32(L['wall']) * rel[..., None] + chroma * rel[..., None] * 0.6
    albedo = np.clip(rel, 0.15, 1.6)[..., None] ** 0.8
    # lights: cove band, lamp pool beside the speaker, shelves / sconces / window
    hx = c.fx + side * c.fw * 2.6
    light = f['cove'][..., None] * np.float32(L['cove']) * L['cove_k']
    light = light + _pool(c, hx, c.fy + c.fw * 0.4, c.fw * 3.0, c.fw * 4.2)[..., None] * np.float32(L['pool']) * L['pool_k']
    if L.get('shelves'): light = light + f['shelves'][..., None] * np.float32(L['cove']) * 0.85
    if L.get('sconces'): light = light + f['sconces'][..., None] * np.float32(L['cove']) * 0.55
    if L.get('window'):
        top, mid, low = (np.float32(v) for v in L['window'])
        yv = np.clip((f['y'] - 0.15) / 0.36, 0, 1)[..., None]
        sky = np.where(yv < 0.5, top * (1 - yv * 2) + mid * yv * 2, mid * (2 - yv * 2) + low * (yv * 2 - 1))
        light = light + f['win'][..., None] * sky * 0.85
    bg = np.clip(bg + light * albedo * 0.32, 0, 1)
    c.img = _relight_subject(c, x, L, bg, side, k)
    c.img = _finish(c, c.img, L, f, k)
    _switch_flash(c, e, since, idx)
    c._fx_outline = e.o.get('outline'); _outline(c, c.img, c._cut_m)


# ---------- room plates for room-swap (built in, defocused so they read as a real room behind a shallow lens) ----------
def _plate_builtin(name, W, H, side):
    L = ROOM_LOOKS[_room_look(name)]
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); y, x = yy / H, xx / W
    wall = np.float32(L['wall'])
    img = np.ones((H, W, 3), np.float32) * wall * (0.85 + 0.25 * np.exp(-((x - 0.5) / 0.6) ** 2))[..., None]
    ceil = y < 0.12                                           # ceiling plane, darker
    img[ceil] *= 0.55
    floor = y > 0.80                                          # floor, dark wood
    img[floor] = np.float32([0.16, 0.10, 0.07]) * (0.7 + 0.3 * ((x[floor] * 23) % 1 > 0.5))[:, None]
    # sofa / furniture mass low behind the speaker
    sofa = (y > 0.64) & (y < 0.82) & (np.abs(x - 0.5) < 0.46)
    img[sofa] = np.float32([0.30, 0.09, 0.09]) if name in ('plum-cove', 'plum', 'dusk') else np.float32([0.20, 0.16, 0.13])
    # cove line + wash
    cove = np.exp(-((y - 0.125) / 0.008) ** 2) * 1.2 + np.exp(-np.clip(y - 0.125, 0, None) / 0.18) * (y > 0.12) * 0.45
    img += cove[..., None] * np.float32(L['cove']) * L['cove_k'] * 0.8
    sx = 0.5 + side * 0.33
    if L.get('shelves') or name in ('library',):
        for r in range(7):
            ry = 0.18 + r * 0.07
            band = (np.abs(y - ry) < 0.004) & (np.abs(x - sx) < 0.15)
            img[band] = np.float32([0.10, 0.06, 0.04])
            glow = np.exp(-((y - ry - 0.012) / 0.012) ** 2) * (np.abs(x - sx) < 0.15)
            img += glow[..., None] * np.float32(L['cove']) * 0.9
            for b in range(9):                                # books: dark vertical blocks with warm edges
                bx = sx - 0.14 + b * 0.031 + ((r * 7 + b * 3) % 5) * 0.002
                book = (x > bx) & (x < bx + 0.022) & (y > ry - 0.055 + ((b * r) % 3) * 0.006) & (y < ry - 0.004)
                img[book] = np.float32([0.22, 0.13, 0.08]) * (0.6 + 0.4 * ((b + r) % 3) / 2)
    if L.get('window'):
        top, mid, low = (np.float32(v) for v in L['window'])
        wx = 0.5 + side * 0.36
        win = (np.abs(x - wx) < 0.13) & (y > 0.16) & (y < 0.58)
        yv = np.clip((y - 0.16) / 0.42, 0, 1)[..., None]
        sky = np.where(yv < 0.55, top * (1 - yv / 0.55) * 0.6 + mid * (yv / 0.55), mid * (1 - (yv - 0.55) / 0.45) + low * ((yv - 0.55) / 0.45))
        sky = np.where(yv > 0.7, sky * 0.4 + np.float32([0.05, 0.03, 0.06]), sky)        # city / horizon silhouette
        img[win] = sky[win] * 1.3
        mull = win & ((np.abs(x - wx) < 0.004) | (np.abs(y - 0.37) < 0.003))
        img[mull] = np.float32([0.06, 0.04, 0.05])
    if L.get('sconces'):
        for sxx in (0.12, 0.88):
            d = np.clip(y - 0.22, 0, None)
            img += (np.exp(-((x - sxx) / (0.02 + d * 0.3)) ** 2) * np.exp(-d / 0.25) * (y > 0.2))[..., None] * np.float32(L['cove']) * 0.6
    # floor lamp on the empty side: shade glow + pool on the wall
    lx = 0.5 + side * 0.40
    shade = np.exp(-(((x - lx) / 0.045) ** 2 + ((y - 0.46) / 0.03) ** 2))
    pool = np.exp(-(((x - lx) / 0.22) ** 2 + ((y - 0.44) / 0.20) ** 2))
    img += shade[..., None] * np.float32(L['pool']) * 1.6 + pool[..., None] * np.float32(L['pool']) * L['pool_k'] * 0.5
    stem = (np.abs(x - lx) < 0.003) & (y > 0.48) & (y < 0.80)
    img[stem] = np.float32([0.05, 0.04, 0.04])
    if name == 'neon':
        for (px, py, col) in ((0.5 - side * 0.30, 0.28, (1.0, 0.25, 0.7)), (0.5 + side * 0.30, 0.36, (0.2, 0.85, 1.0))):
            ring = np.exp(-((np.sqrt(((x - px) / 0.09) ** 2 + ((y - py) / 0.05) ** 2) - 1) / 0.08) ** 2)
            img += ring[..., None] * np.float32(col) * 0.9
    img = np.clip(img, 0, 1.4)
    # shallow depth of field: big blur, then a little bloom
    img = cv2.GaussianBlur(img, (0, 0), W * 0.012)
    bloom = cv2.GaussianBlur(np.clip(img - 0.6, 0, None), (0, 0), W * 0.03)
    return np.clip(img + bloom * 0.6, 0, 1).astype(np.float32)


def _plate(c, e, name, side):
    key = ('plate', name, c.W, c.H, side)
    if key in e.state: return e.state[key]
    pad = 1.08                                                 # room to drift for parallax
    PW, PH = int(c.W * pad), int(c.H * pad)
    if os.path.exists(name):
        im = Image.open(name).convert('RGB'); sw, sh = im.size; s = max(PW / sw, PH / sh)
        im = im.resize((max(PW, int(sw * s)), max(PH, int(sh * s))), Image.LANCZOS)
        l, t = (im.width - PW) // 2, (im.height - PH) // 2
        p = np.asarray(im.crop((l, t, l + PW, t + PH)), np.float32) / 255.0
        bl = float(e.o.get('blur', 0.006))
        if bl > 0: p = cv2.GaussianBlur(p, (0, 0), c.W * bl)
        p = p * float(e.o.get('plate_expo', 1.0))
    else:
        p = _plate_builtin(_room_look(name), PW, PH, side)
    lum = p @ _LUM
    half = p[:, :PW // 2].mean(), p[:, PW // 2:].mean()
    e.state[key] = (p, float(lum.mean()), p.reshape(-1, 3).mean(0), 1 if half[1] > half[0] else -1)
    return e.state[key]


@effect('room-swap', '[SahavEffects 81 Room Swap] a new room behind you (built-in dark warm rooms or any photo), parallax with your head, you relit to match')
def fx_room_swap(c, e):
    k = _ramp(c, e)
    if k <= 0: return
    name, idx, since = _room_seq(c, e, 'plates', 'plum-cove')
    side = _room_side(c, e)
    p, plum, pmean, bright_side = _plate(c, e, name, side)
    if 'fx0' not in e.state: e.state['fx0'] = (c.fx, c.fy)
    par = float(e.o.get('parallax', 0.10))
    dx = -(c.fx - e.state['fx0'][0]) * par; dy = -(c.fy - e.state['fx0'][1]) * par * 0.5
    PH, PW = p.shape[:2]
    x0 = int(clamp((PW - c.W) / 2 + dx, 0, PW - c.W)); y0 = int(clamp((PH - c.H) / 2 + dy, 0, PH - c.H))
    bg = p[y0:y0 + c.H, x0:x0 + c.W]
    look = ROOM_LOOKS[_room_look(name)] if not os.path.exists(name) else None
    if look is None:                                          # photo plate: derive the speaker's relight from the plate itself
        tint = np.clip(pmean / max(1e-3, pmean.mean()), 0.85, 1.15)
        look = dict(sub=tuple(0.6 + 0.4 * tint), sub_e=float(np.clip(0.75 + plum * 0.6, 0.82, 1.0)),
                    rim=tuple(np.clip(pmean / max(1e-3, pmean.max()), 0.3, 1.0)), cove=tuple(np.clip(pmean * 2.2, 0, 1)), vig=0.35)
        side_l = bright_side
    else:
        side_l = side
    # choke the mask a hair so the old wall never shows round the edge
    c.img = _relight_subject(c, c.img, look, bg, side_l, k, rim_k=0.75)
    f = _room_fields(c, e, side)
    c.img = _finish(c, c.img, look, f, k)
    _switch_flash(c, e, since, idx)
    c._fx_outline = e.o.get('outline'); _outline(c, c.img, c._cut_m)


@effect('cutout-check', '[debug] a thin green line on the edge of your cutout (the person mask), room dimmed, so we can see where the cutout fails')
def fx_cutout_check(c, e):
    m = np.clip((c.m - 0.32) / 0.48, 0, 1)                 # the same edge room-mood / room-swap cut on
    dim = float(e.o.get('dim', 0.45))
    c.img = c.img * (1 - dim * (1 - m))[..., None]
    c._fx_outline = e.o.get('outline', 'green'); _outline(c, c.img, m)


# ---------- SahavEffects 82 · Hair Flash ----------
# The head hair turns deep red for 2-3 frames (~0.1 s) about two frames BEFORE a new red caption card.
# Face, skin and the room stay natural.
# Hair = person mask above the brow line (face box from the tracker), dark pixels only, inside a head-wide band.
#   hair-flash  82  at=0.4|2.1 (video seconds of each flash; put them ~0.08 s before the caption card)
#                   color=red|#B0121E, strength=1, len=0.125 (seconds), beard=0|1 (also tint the beard / jaw hair)
ALIASES.update({'hairflash': 'hair-flash', 'hair-tint': 'hair-flash', 'red-hair': 'hair-flash', 'hair': 'hair-flash'})
_HAIR_COLORS = {'red': (0.70, 0.04, 0.07), 'crimson': (0.62, 0.02, 0.10), 'orange': (0.85, 0.30, 0.04), 'blue': (0.06, 0.20, 0.85),
                'gold': (0.85, 0.62, 0.10), 'purple': (0.45, 0.06, 0.70)}


def _hair_mask(c, beard=False):
    """soft 0..1 hair weight: person mask x above-the-brow band (or jaw band) x darkness x head-wide box"""
    yy, xx = np.mgrid[0:c.H, 0:c.W].astype(np.float32)
    fw = max(8.0, c.fw)
    brow = c.fy - 0.42 * fw                                   # face-box centre minus ~0.42 width = brow line
    above = np.clip((brow - yy) / (0.18 * fw), 0, 1)
    wide = np.clip(1 - (np.abs(xx - c.fx) - 0.95 * fw) / (0.35 * fw), 0, 1)
    top = np.clip((yy - (c.fy - 2.6 * fw)) / (0.2 * fw), 0, 1)
    band = above * wide * top
    if beard:
        jaw = np.clip((yy - (c.fy + 0.15 * fw)) / (0.15 * fw), 0, 1) * np.clip(((c.fy + 1.05 * fw) - yy) / (0.15 * fw), 0, 1)
        band = np.maximum(band, jaw * np.clip(1 - (np.abs(xx - c.fx) - 0.55 * fw) / (0.2 * fw), 0, 1))
    lum = c.img @ _LUM
    dark = np.clip((0.62 - lum) / 0.30, 0, 1)                 # hair is the dark part; skin / wall stay out
    m = c.m if c.m.dtype != np.uint8 else c.m.astype(np.float32) / 255
    return cv2.GaussianBlur(band * dark * m, (0, 0), max(1.0, fw * 0.02))


@effect('hair-flash', '[SahavEffects 82 Hair Flash] your hair flashes deep red for ~0.1 s on cue (just before each new caption card); face and room stay natural')
def fx_hair_flash(c, e):
    cues = [float(x) - e.start for x in str(e.o.get('at', '')).split('|') if x.strip()] or [0.0]
    ln = float(e.o.get('len', 0.125))
    k = 0.0
    for q in cues:                                            # 1 frame in, hold, 1 frame out (24 fps measured)
        u = c.lt - q
        if 0 <= u <= ln:
            k = max(k, clamp(u / 0.035) * clamp((ln - u) / 0.04))
    k *= float(e.o.get('strength', 1.0))
    if k <= 0: return
    col = str(e.o.get('color', 'red')).lower()
    rgb = np.float32(_HAIR_COLORS.get(col, None) or [int(col.lstrip('#')[i:i + 2], 16) / 255 for i in (0, 2, 4)])
    hm = _hair_mask(c, str(e.o.get('beard', '0')) in ('1', 'true', 'yes')) * k
    lum = c.img @ _LUM
    tint = np.clip(rgb * (0.28 + 1.5 * lum[..., None]), 0, 1)   # keeps the strands light and shade, a deep red
    c.img = c.img * (1 - hm[..., None]) + tint * hm[..., None]
