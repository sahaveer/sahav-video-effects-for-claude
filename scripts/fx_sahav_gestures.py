# ---------- SahavEffects · Gestures pack (our own effects) ----------
# SahavEffects 69-79.
# Loaded into fx.py's globals after fx_sahav.py. Hand-driven effects read MediaPipe Hand Landmarker
# (models/hand_landmarker.task, Apache-2.0). When no hand is found they fall back to an automatic path,
# so they still work on a take where the speaker holds a mic.
#   air-marker    69  a red marker stroke circles a word above you, following your fingertip (else an auto circle)
#   screen-dive   70  a phone appears in your hand, the camera dives into its screen, the screen clip goes full frame
#   finger-tags   71  "step 1 / step 2 / step 3" pills pinned to each raised fingertip
#   face-lock     72  room goes dark, a photo card flashes your other clips with your face locked to one spot
#   glass-swipe   73  a B-roll is wiped away by a bright glass line that sweeps across, revealing you
#   hand-frame    74  a magnifying glass rectangle stretched between your two pinching hands
#   pocket-proof  75  a REAL proof card appears on your raised hand, then you throw it away
#   clap-wave     76  on your clap a circle bursts out behind you revealing a wall of your reel covers
#   ball-toss     77  a paper ball flies up from your hand, the camera follows it into a white flash
#   rewind        78  the video plays backwards fast with ghosting and RGB split, back to where you say
#   list-title    79  a fixed "10 new video effects" title + a "01 name" index label that swaps per item
# Rule: words, proof cards and numbers on screen are the speaker's own or real.

GST_YEL, GST_RED, GST_INK = (244, 211, 74), (224, 53, 59), (26, 26, 30)
FONT['gst'] = FONT['ui']; WGHT['gst'] = (32, 820)      # titles / labels: Inter extra-bold
FONT['gstb'] = FONT['ui']; WGHT['gstb'] = (32, 920)    # big words: Inter black
FONT['gstp'] = FONT['ui']; WGHT['gstp'] = (24, 700)    # pills
ALIASES.update({'airmarker': 'air-marker', 'marker-circle': 'air-marker', 'finger-circle': 'air-marker',
                'screendive': 'screen-dive', 'phone-dive': 'screen-dive', 'dive': 'screen-dive',
                'fingertags': 'finger-tags', 'step-tags': 'finger-tags', 'count-tags': 'finger-tags',
                'facelock': 'face-lock', 'face-montage': 'face-lock',
                'glassswipe': 'glass-swipe', 'hand-swipe': 'glass-swipe', 'swipe-reveal': 'glass-swipe',
                'handframe': 'hand-frame', 'glass-frame': 'hand-frame', 'lens': 'hand-frame',
                'pocketproof': 'pocket-proof', 'proof-card': 'pocket-proof', 'proof-throw': 'pocket-proof',
                'clapwave': 'clap-wave', 'clap': 'clap-wave', 'balltoss': 'ball-toss', 'toss': 'ball-toss',
                'reverse': 'rewind', 'vhs-rewind': 'rewind', 'listtitle': 'list-title', 'list': 'list-title', 'index-label': 'list-title'})
CARD_FX = tuple(CARD_FX) + ('screen-dive', 'face-lock', 'glass-swipe', 'pocket-proof', 'clap-wave')
HAND_MODEL = os.path.join(ROOT, 'models', 'hand_landmarker.task')
TIPS = (8, 12, 16, 20, 4)          # index, middle, ring, pinky, thumb
PIPS = (6, 10, 14, 18, 3)


# ---------- hand tracking (a pre-pass over the source for the effect's window) ----------
def _hand_track(e):
    """Per frame of the effect window: up to two hands (side 0 = left in the picture, 1 = right), 21 landmarks each,
    normalised 0-1. Gaps up to 0.3 s are bridged, light smoothing. Returns dict or None (no source / no model)."""
    if 'hands' in e.state: return e.state['hands']
    e.state['hands'] = None
    src = globals().get('FX_SRC'); fps = float(globals().get('FX_FPS', 30.0))
    if str(e.o.get('hand', '1')).lower() in ('0', 'no', 'off') or not src or not os.path.exists(HAND_MODEL): return None
    try:
        import mediapipe as mp
        from mediapipe.tasks.python import vision
        from mediapipe.tasks.python.core.base_options import BaseOptions
    except Exception:
        return None
    sw, sh = globals().get('FX_SW', 720), globals().get('FX_SH', 1280)
    aw = 360 if sw <= sh else 640; ah = int(round(aw * sh / sw / 2)) * 2
    t0 = max(0.0, e.start - 0.3); dur = e.d + 0.6
    lm = vision.HandLandmarker.create_from_options(vision.HandLandmarkerOptions(
        base_options=BaseOptions(model_asset_path=HAND_MODEL), running_mode=vision.RunningMode.VIDEO, num_hands=2,
        min_hand_detection_confidence=0.45, min_hand_presence_confidence=0.45, min_tracking_confidence=0.45))
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-ss', f'{t0:.3f}', '-t', f'{dur:.3f}', '-i', src, '-vf',
                          f'fps={fps},scale={aw}:{ah}', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE, bufsize=10 ** 8)
    raw = []; n = aw * ah * 3; k = 0
    try:
        while True:
            b = p.stdout.read(n)
            if len(b) < n: break
            fr = np.frombuffer(b, np.uint8).reshape(ah, aw, 3)
            r = lm.detect_for_video(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(fr)), int(k * 1000 / fps))
            raw.append([np.array([[q.x, q.y] for q in h], np.float32) for h in r.hand_landmarks]); k += 1
    finally:
        if p.poll() is None: p.kill()
        p.stdout.close(); p.wait(); lm.close()
    N = len(raw)
    if not N: return None
    A = np.full((N, 2, 21, 2), np.nan, np.float32); last = [None, None]
    for i, hs in enumerate(raw):
        hs = sorted(hs, key=lambda h: h[0, 0])[:2]
        if len(hs) == 2: sides = [0, 1]
        elif len(hs) == 1:
            w = hs[0][0]
            if last[0] is not None and last[1] is not None:
                sides = [0 if np.linalg.norm(w - last[0]) <= np.linalg.norm(w - last[1]) else 1]
            elif last[0] is not None: sides = [0 if np.linalg.norm(w - last[0]) < 0.25 else 1]
            elif last[1] is not None: sides = [1 if np.linalg.norm(w - last[1]) < 0.25 else 0]
            else: sides = [0 if w[0] < 0.5 else 1]
        else: sides = []
        for s, h in zip(sides, hs): A[i, s] = h; last[s] = h[0]
    real = ~np.isnan(A[:, :, 0, 0])
    gap = int(0.3 * fps)
    for s in range(2):
        idx = np.where(real[:, s])[0]
        if len(idx) < 2: continue
        for a_, b_ in zip(idx[:-1], idx[1:]):
            if 1 < b_ - a_ <= gap:
                for j in range(a_ + 1, b_):
                    f = (j - a_) / (b_ - a_); A[j, s] = A[a_, s] * (1 - f) + A[b_, s] * f
        pres = ~np.isnan(A[:, s, 0, 0]); sm = A[:, s].copy()
        for j in np.where(pres)[0]:
            lo, hi = max(0, j - 1), min(N, j + 2); win = A[lo:hi, s][pres[lo:hi]]
            sm[j] = win.mean(0)
        A[:, s] = sm
    e.state['hands'] = {'t0': t0, 'fps': fps, 'A': A, 'real': real}
    return e.state['hands']


def _hands_at(c, e, t=None):
    """{side: (21, 2) landmarks in output pixels} at video time t (default now)."""
    H = _hand_track(e)
    if not H: return {}
    k = int(round(((c.t if t is None else t) - H['t0']) * H['fps']))
    if k < 0 or k >= len(H['A']): return {}
    out = {}
    for s in range(2):
        p = H['A'][k, s]
        if not np.isnan(p[0, 0]): out[s] = p * np.float32([c.W, c.H])
    return out


def _hand_frames(c, e, t0, t1):
    """[(video t, {side: pts})] for every analysed frame between t0 and t1 (video seconds)."""
    H = _hand_track(e)
    if not H: return []
    out = []
    for k in range(max(0, int((t0 - H['t0']) * H['fps'])), min(len(H['A']), int((t1 - H['t0']) * H['fps']) + 1)):
        t = H['t0'] + k / H['fps']; d = {}
        for s in range(2):
            p = H['A'][k, s]
            if not np.isnan(p[0, 0]): d[s] = p * np.float32([c.W, c.H])
        out.append((t, d))
    return out


def _extended(h):
    """Which of index, middle, ring, pinky, thumb are straight (tip far from the wrist / pinky base)."""
    w = h[0]; out = []
    for tip, pip in zip(TIPS[:4], PIPS[:4]):
        out.append(np.linalg.norm(h[tip] - w) > np.linalg.norm(h[pip] - w) * 1.22)
    out.append(np.linalg.norm(h[4] - h[17]) > np.linalg.norm(h[3] - h[17]) * 1.12)
    return out


def _raised(c, h):
    """A hand counts as raised when its index tip is above the chin."""
    return h[8][1] < c.fy + c.fw * 0.9


# ---------- small drawing helpers ----------
def _tt(s, size, kind='gstb', accent=GST_YEL, base=(255, 255, 255), shadow=None):
    """One line, ~word~ = accent colour; leading digits (e.g. '10 new ...') also accent if '^' starts the line."""
    parts = []
    for j, p in enumerate(s.split('~')):
        if p: parts.append((p, bool(j % 2)))
    sh = int(size * 0.07) if shadow is None else shadow
    segs = [text_img(p, size, kind, accent if a else base, shadow=sh) for p, a in parts]
    pad = int(size * 0.2 + sh * 2.5) + 4
    W_ = sum(sg.width - 2 * pad for sg in segs) + 2 * pad; H_ = max(sg.height for sg in segs)
    im = Image.new('RGBA', (W_, H_), (0, 0, 0, 0)); x = 0
    for sg in segs: im.alpha_composite(sg, (x, (H_ - sg.height) // 2)); x += sg.width - 2 * pad
    return im


def _stroke_layer(c, pts, color, width, glow=True):
    """A marker stroke (polyline) on a full-frame RGBA layer, with round ends and a soft glow."""
    lay = Image.new('RGBA', (c.W, c.H), (0, 0, 0, 0))
    if len(pts) < 2: return lay
    d = ImageDraw.Draw(lay); P = [tuple(map(float, p)) for p in pts]
    d.line(P, fill=color + (255,), width=int(width), joint='curve')
    r = width / 2
    for p in (P[0], P[-1]): d.ellipse([p[0] - r, p[1] - r, p[0] + r, p[1] + r], fill=color + (255,))
    if glow:
        g = lay.filter(ImageFilter.GaussianBlur(width * 0.9)); g.putalpha(g.split()[3].point(lambda v: int(v * 0.55)))
        out = Image.new('RGBA', (c.W, c.H), (0, 0, 0, 0)); out.alpha_composite(g); out.alpha_composite(lay); return out
    return lay


def _chaikin(pts, n=2):
    P = np.asarray(pts, np.float32)
    for _ in range(n):
        if len(P) < 3: break
        Q = [P[0]]
        for a, b in zip(P[:-1], P[1:]): Q += [0.75 * a + 0.25 * b, 0.25 * a + 0.75 * b]
        Q.append(P[-1]); P = np.array(Q)
    return P


def _cover_np(im, w, h, zoom=1.0):
    """PIL image -> float RGB array w x h, cover-fit (crop), optional zoom."""
    im = im.convert('RGB'); s = max(w / im.width, h / im.height) * zoom
    r = im.resize((max(1, int(im.width * s + 0.5)), max(1, int(im.height * s + 0.5))), Image.BILINEAR)
    x0, y0 = (r.width - w) // 2, (r.height - h) // 2
    return np.asarray(r.crop((x0, y0, x0 + w, y0 + h)), np.float32) / 255.0


def _media(e, t):
    """The effect's media at local time t: clip= a video file that plays, else the images folder cycling every `every` s."""
    clip = e.o.get('clip')
    if clip and os.path.isfile(clip):
        st = e.state.setdefault('clip', {})
        if 'cap' not in st:
            st['cap'] = cv2.VideoCapture(clip); st['k'] = -1; st['fps'] = st['cap'].get(cv2.CAP_PROP_FPS) or 30.0
            st['n'] = max(1, int(st['cap'].get(cv2.CAP_PROP_FRAME_COUNT) or 1)); st['off'] = float(e.o.get('clip_at', 0))
        k = int((t + st['off']) * st['fps']) % st['n']
        if k != st['k']:
            if k != st['k'] + 1: st['cap'].set(cv2.CAP_PROP_POS_FRAMES, k)
            ok, fr = st['cap'].read()
            if ok: st['im'] = Image.fromarray(cv2.cvtColor(fr, cv2.COLOR_BGR2RGB))
            st['k'] = k
        if st.get('im') is not None: return st['im']
    cards = e.cards or []
    if not cards: return None
    every = float(e.o.get('every', 0.0) or 0)
    return cards[int(t / every) % len(cards)] if every > 0 else cards[0]


def _polaroid(im, w, h, border, tint=(250, 250, 247)):
    card = Image.new('RGBA', (w + 2 * border, h + 2 * border), tint + (255,))
    card.paste(im.convert('RGB').resize((w, h), Image.BILINEAR), (border, border))
    return card


def _motion_blur(img, dx, dy):
    n = int(max(abs(dx), abs(dy)))
    if n < 2: return img
    n = min(n, 151) | 1; k = np.zeros((n, n), np.float32); c0 = n // 2
    L = max(abs(dx), abs(dy))
    for i in range(n):
        f = (i - c0) / max(1, c0)
        x, y = int(round(c0 + f * c0 * dx / L)), int(round(c0 + f * c0 * dy / L)); k[y, x] = 1
    k /= k.sum(); return cv2.filter2D(img, -1, k, borderType=cv2.BORDER_REFLECT)


def _zoom_about(img, z, cx, cy, W, H):
    M = np.float32([[z, 0, cx - z * cx], [0, z, cy - z * cy]])
    return cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)


def _zoom_blur(img, z, cx, cy, W, H, spread=0.12, n=4):
    acc = np.zeros_like(img)
    for j in range(n): acc += _zoom_about(img, z * (1 - spread * j / max(1, n - 1)), cx, cy, W, H)
    return acc / n


# ---------- 69 air-marker ----------
@effect('air-marker', 'a red marker stroke circles a word above you, following your raised fingertip (else an auto circle)')
def fx_air_marker(c, e):
    """text ('the ~hook~', ~word~ = yellow), at (video s the stroke starts), dur (stroke length, 1.1 s),
    path (auto | finger | circle), color (hex, default marker red), size, y (0-1, word centre)."""
    u = c.W / 1080.0; text = e.o.get('text', 'the ~hook~'); size = float(e.o.get('size', 1.0))
    at = _vsec(e, 'at', 1, [0.1])[0]; dur = float(e.o.get('dur', 1.1)); col = rgb(e.o.get('color'), GST_RED)
    wi = cached(e, 'word', lambda: _tt(text, 112 * u * size))
    if 'mode' not in e.state:
        mode = str(e.o.get('path', 'auto')).lower(); trail = []
        if mode in ('auto', 'finger'):
            for t, hs in _hand_frames(c, e, e.start + at, e.start + at + dur):
                tips = [h[8] for h in hs.values() if _raised(c, h)]
                if tips: trail.append((t, min(tips, key=lambda p: p[1])))
            P = np.array([p for _, p in trail]) if trail else np.zeros((0, 2))
            span = min(np.ptp(P[:, 0]), np.ptp(P[:, 1]) * 2) if len(trail) > 3 else 0   # a real loop moves both ways
            if mode == 'auto': mode = 'finger' if len(trail) >= max(4, 0.6 * dur * c.fps) and span > max(160 * u, wi.width * 0.7) else 'circle'
        e.state['mode'], e.state['trail'] = mode, trail
        rx, ry = wi.width * 0.6, wi.height * 0.95; ph0 = math.radians(40)
        if mode == 'finger':
            P = np.array([p for _, p in trail]); cx, cy = float(np.median(P[:, 0])), float(np.median(P[:, 1]))
        elif trail:                                        # the speaker's finger is up: the circle starts at the speaker's fingertip
            tx, ty = trail[0][1]; cx, cy = float(tx) - rx * math.cos(ph0), float(ty) + ry * math.sin(ph0)
        else:
            cx = clamp(c.fx, wi.width * 0.62, c.W - wi.width * 0.62)
            head_top = c.fy - c.fw * 1.3; cy = head_top - wi.height * 0.55
            if cy - wi.height * 0.9 < c.H * 0.03: cy = c.fy + c.fw * 1.55   # no room above the speaker's hair: on the chest
        if 'y' in e.o: cy = c.H * float(e.o['y'])
        e.state['pos'] = (clamp(cx, rx + 10 * u, c.W - rx - 10 * u), clamp(cy, ry + 10 * u, c.H * 0.9))
    cx, cy = e.state['pos']; out = fade(c, e, 0.15)
    wk = clamp(c.lt / 0.2)
    place(c, _blur(wi, (1 - wk) * 10 * u), cx, cy, 1.0, 0, wk * out)
    lp = c.lt - at
    if lp <= 0: return
    if e.state['mode'] == 'finger':
        pts = [p for t, p in e.state['trail'] if t <= c.t]
        if len(pts) < 2: return
        P = _chaikin(pts, 2)
    else:
        rx, ry = wi.width * 0.6, wi.height * 0.95
        p = ease_inout(clamp(lp / dur)) * 1.1; n = max(2, int(80 * p))
        th = math.radians(40) + np.linspace(0, 2 * math.pi * p, n)                   # starts upper right, runs left over the top
        wob = 1 + 0.05 * np.sin(3 * th + 0.7) + 0.03 * np.sin(5 * th)
        sp = 1 - 0.06 * (th - th[0]) / (2 * math.pi)                                 # spiral in a little: loose, hand-drawn
        x = cx + rx * wob * sp * np.cos(th); y = cy - ry * wob * sp * np.sin(th) + 0.12 * ry * (th - th[0]) / math.pi
        a = math.radians(-6); P = np.stack([cx + (x - cx) * math.cos(a) - (y - cy) * math.sin(a), cy + (x - cx) * math.sin(a) + (y - cy) * math.cos(a)], 1)
    L = to_np(_stroke_layer(c, P, col, 9 * u * size))
    xx, yy = grid(c)                                         # no line across the speaker's face: the ring passes behind the speaker's head
    fe = ((xx - c.fx) / (c.fw * 0.95)) ** 2 + ((yy - (c.fy - c.fw * 0.3)) / (c.fw * 1.65)) ** 2
    L[..., 3] *= 1 - np.clip((1.3 - fe) / 0.3, 0, 1) * c.m
    comp(c, L, 0, 0, out)


# ---------- 70 screen-dive ----------
@effect('screen-dive', 'a phone appears in your hand, the camera dives into its screen and the screen clip becomes full frame')
def fx_screen_dive(c, e):
    """clip (a video for the screen) or images (folder); at (video s the dive starts, default 45%), dive (0.3 s),
    side (left/right, used when no hand is seen), size (phone width, 0.26 of the frame), tilt (deg)."""
    u = c.W / 1080.0; at = _vsec(e, 'at', 1, [e.d * 0.45])[0]; dive = float(e.o.get('dive', 0.3))
    scr = _media(e, max(0.0, c.lt)) or Image.fromarray((np.clip(c.img, 0, 1) * 255).astype(np.uint8))
    if c.lt >= at + dive:                                     # the screen is now the shot
        q = clamp((c.lt - at - dive) / 0.15)
        full = _cover_np(scr, c.W, c.H)
        if q < 1: full = cv2.GaussianBlur(full, (0, 0), max(0.5, (1 - q) * 10 * u))
        c.img = full; c.m = np.zeros_like(c.m); return
    pw = int(c.W * float(e.o.get('size', 0.26))); tilt = float(e.o.get('tilt', 12))
    if 'anchor' not in e.state: e.state['anchor'] = None
    hs = _hands_at(c, e); up = [h for h in hs.values() if _raised(c, h) or h[9][1] < c.fy + c.fw * 2.0]
    if up:
        h = min(up, key=lambda h: h[9][1]); ax, ay = float(h[9][0]), float(h[9][1]) - pw * 0.75
        tilt = -tilt if ax > c.fx else tilt
    else:
        side = e.o.get('side') or ('left' if c.fx > c.W * 0.5 or c.fx - c.fw * 1.9 > pw * 0.6 else 'right')
        ax = c.fx + (-1 if side == 'left' else 1) * c.fw * 1.75; ay = c.fy - c.fw * 0.1
        tilt = tilt if side == 'left' else -tilt
    ax = clamp(ax, pw * 0.6, c.W - pw * 0.6); ay = clamp(ay, pw * 1.1, c.H - pw * 1.1)
    if e.state['anchor'] is None: e.state['anchor'] = (ax, ay)
    ox, oy = e.state['anchor']; ax, ay = ox * 0.6 + ax * 0.4, oy * 0.6 + ay * 0.4; e.state['anchor'] = (ax, ay)
    ph = _phone(pw, scr.convert('RGB'))
    k = ease_out(c.lt / 0.22)
    if c.lt < at:
        place(c, shadowed(ph, int(14 * u), int(8 * u), 120), ax, ay + (1 - k) * c.H * 0.25, 0.9 + 0.1 * k, tilt * (0.6 + 0.4 * k), k)
        return
    q = clamp((c.lt - at) / dive); qe = q * q * (3 - 2 * q)
    place(c, ph, ax, ay, 1.0, tilt * (1 - qe))
    z = 1 + qe * (c.W / (pw * 0.92) - 1)
    img = _zoom_blur(c.img, z, ax, ay, c.W, c.H, spread=0.18 * math.sin(math.pi * q) + 0.02)
    full = _cover_np(scr, c.W, c.H); f = clamp((q - 0.55) / 0.45)
    c.img = (img * (1 - f) + cv2.GaussianBlur(full, (0, 0), max(0.5, (1 - f) * 14 * u)) * f).astype(np.float32)
    c.m = c.m * (1 - qe)


# ---------- 71 finger-tags ----------
def _pill(s, size, num_col=GST_YEL):
    words = s.split(); segs = []
    for w in words:
        segs.append((w, num_col if any(ch.isdigit() for ch in w) else (255, 255, 255)))
    f = font('gstp', size); gap = size * 0.28
    tw = sum(f.getlength(w) for w, _ in segs) + gap * (len(segs) - 1)
    ph = int(size * 1.75); pw = int(tw + size * 1.3)
    im = rrect(pw, ph, ph / 2, (30, 30, 33, 228), outline=(255, 255, 255, 60), width=max(1, int(size * 0.06)))
    d = ImageDraw.Draw(im); x = size * 0.65
    for w, col in segs: d.text((x, ph / 2), w, font=f, fill=col + (255,), anchor='lm'); x += f.getlength(w) + gap
    return shadowed(im, int(size * 0.35), int(size * 0.15), 110)


@effect('finger-tags', '"step 1 / step 2 / step 3" pills pinned to each raised fingertip on thin leader lines')
def fx_finger_tags(c, e):
    """text (tags with |, default 'step 1|step 2|step 3'), at (video s per tag; default: as each finger comes up),
    size, color (number colour)."""
    u = c.W / 1080.0; tags = (e.o.get('text') or 'step 1|step 2|step 3').split('|'); n = len(tags)
    numc = rgb(e.o.get('color'), GST_YEL); size = float(e.o.get('size', 1.0))
    pills = cached(e, 'pills', lambda: [_pill(s, 34 * u * size, numc) for s in tags])
    if 'times' not in e.state:
        times = _vsec(e, 'at', n, [])
        if len(times) < n:                                  # auto: tag k shows when k+1 fingers are up
            first = [None] * n
            for t, hs in _hand_frames(c, e, e.start, e.end):
                cnt = max((sum(_extended(h)[:4]) for h in hs.values()), default=0)
                for k in range(min(cnt, n)):
                    if first[k] is None: first[k] = t - e.start
            auto = [0.05 + 0.45 * k for k in range(n)]
            prev = 0.0
            for k in range(len(times), n):
                v = first[k] if first[k] is not None else max(auto[k], prev + 0.3)
                times.append(max(v, prev)); prev = times[-1]
        e.state['times'] = times
    times = e.state['times']; out = fade(c, e, 0.15)
    hs = _hands_at(c, e)
    hand = max(hs.values(), key=lambda h: (_raised(c, h), sum(_extended(h)[:4]), -h[8][1])) if hs else None
    tips = []
    for k in range(n):
        if hand is not None: tips.append(hand[TIPS[k % 5]])
        else:                                                 # no hand: a small column beside the speaker's head
            room_above = c.fy - c.fw * 1.4 > c.H * 0.12
            if room_above: tips.append(np.float32([c.fx + (k - (n - 1) / 2) * c.fw * 0.55, c.fy - c.fw * 1.25]))
            else: tips.append(np.float32([c.fx + c.fw * 1.15, c.fy + c.fw * (0.35 + 0.0 * k)]))
    boxes = []
    for k in range(n):
        tk = clamp((c.lt - times[k]) / 0.16)
        if tk <= 0: continue
        pi = pills[k]; tx, ty = float(tips[k][0]), float(tips[k][1])
        vw, vh = pi.width * 0.8, 34 * u * size * 1.75                 # the visible pill (the image has shadow padding)
        px, py = tx + 42 * u, ty - 95 * u
        px = clamp(px, pi.width / 2 + 6, c.W - pi.width / 2 - 6)
        for _ in range(4):                                     # stack upwards instead of overlapping
            hit = [b for b in boxes if px - vw / 2 < b[2] and px + vw / 2 > b[0] and py + vh / 2 > b[1] and py - vh / 2 < b[3]]
            if not hit: break
            py = min(b[1] for b in hit) - vh * 0.65
        py = clamp(py, vh, c.H - vh)
        boxes.append((px - vw / 2, py - vh / 2, px + vw / 2, py + vh / 2))
        lay = Image.new('RGBA', (c.W, c.H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
        ex, ey = px - pi.width * 0.22, py + pi.height * 0.22
        d.line([(tx, ty), (tx + (ex - tx) * tk, ty + (ey - ty) * tk)], fill=(255, 255, 255, 210), width=max(2, int(2.4 * u)))
        r = 6 * u; d.ellipse([tx - r, ty - r, tx + r, ty + r], fill=GST_YEL + (255,))
        comp(c, lay, 0, 0, out * clamp(tk * 2))
        place(c, pi, px, py, 0.7 + 0.3 * ease_back(tk), 0, out * tk)


# ---------- 72 face-lock ----------
def _face_crop(im, cw, ch, face_frac=0.34, at=(0.5, 0.42)):
    """Crop im (PIL) to cw x ch so the speaker's face sits at `at` and is face_frac of the width (YuNet)."""
    a = np.asarray(im.convert('RGB')); h, w = a.shape[:2]; s0 = 640.0 / max(h, w)
    sm = cv2.resize(a, (int(w * s0), int(h * s0)))
    det = cv2.FaceDetectorYN.create(os.path.join(ROOT, 'models', 'yunet.onnx'), '', (sm.shape[1], sm.shape[0]), 0.6, 0.3, 20)
    _, f = det.detect(cv2.cvtColor(sm, cv2.COLOR_RGB2BGR))
    if f is not None and len(f):
        r = max(f, key=lambda r: r[2] * r[3]); fx_, fy_, fw_ = (r[0] + r[2] / 2) / s0, (r[1] + r[3] / 2) / s0, r[2] / s0
        sc = cw * face_frac / fw_
    else:
        sc = max(cw / w, ch / h); fx_, fy_ = w / 2, h * 0.4
    M = np.float32([[sc, 0, cw * at[0] - fx_ * sc], [0, sc, ch * at[1] - fy_ * sc]])
    out = cv2.warpAffine(a, M, (cw, ch), flags=cv2.INTER_AREA if sc < 1 else cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    return Image.fromarray(out)


@effect('face-lock', 'the room goes dark and a photo card flashes your other clips, your face locked to one spot')
def fx_face_lock(c, e):
    """images (folder of the speaker's other clips / photos: real ones; else frames of this video), every (s per photo,
    default 2 frames), y (card centre, 0.33), size (card width, 0.5), face (face width in the card, 0.34)."""
    u = c.W / 1080.0; cw = int(c.W * float(e.o.get('size', 0.5))); ch = int(cw * 1.27); b = max(6, int(12 * u))
    def build():
        rnd = random.Random(7); out = []
        for im in (e.cards or [])[:40]:
            out.append((_face_crop(im, cw, ch, float(e.o.get('face', 0.34))), rnd.uniform(-5, 5)))
        return out
    cards = cached(e, 'cards', build)
    if not cards: return
    k = ease_out(c.lt / 0.15) * fade(c, e, 0.1)
    bg = cv2.GaussianBlur(c.img, (0, 0), c.W / 38) * (1 - 0.62 * k) + c.img * 0
    c.img = (c.img * (1 - k) + bg * k).astype(np.float32); c.m = c.m * (1 - k)
    every = float(e.o.get('every', 0) or 0) or 2.0 / c.fps
    j = int(max(0.0, c.lt - 0.1) / every) % len(cards); im, rot = cards[j]
    card = cached(e, f'p{j}', lambda: shadowed(_polaroid(im, cw, ch, b), int(16 * u), int(10 * u), 150))
    drop = ease_out(c.lt / 0.18)
    place(c, card, c.W / 2, c.H * float(e.o.get('y', 0.33)) + (1 - drop) * 40 * u, 0.94 + 0.06 * drop, rot - (1 - drop) * 10, k)


# ---------- 73 glass-swipe ----------
@effect('glass-swipe', 'a B-roll is wiped away by a bright glass line sweeping across with your hand, revealing you')
def fx_glass_swipe(c, e):
    """clip or images (the B-roll), at (video s the wipe starts, default 45%), dur (0.45 s), dir (ltr / rtl),
    slant (deg, 10)."""
    u = c.W / 1080.0; at = _vsec(e, 'at', 1, [e.d * 0.45])[0]; dur = float(e.o.get('dur', 0.45))
    br = _media(e, c.lt)
    if br is None: return
    B = _cover_np(br, c.W, c.H, 1.0 + 0.04 * clamp(c.lt / max(0.1, e.d)))
    p = clamp((c.lt - at) / dur)
    if p >= 1: return
    pe = ease_inout(p); rtl = str(e.o.get('dir', 'ltr')).lower() == 'rtl'
    xx, yy = grid(c); sl = math.tan(math.radians(float(e.o.get('slant', 10))))
    pos = -0.15 * c.W + pe * 1.3 * c.W
    line = (c.W - pos if rtl else pos) + sl * (yy - c.H / 2)
    d = (line - xx) if not rtl else (xx - line)                 # > 0 where the speaker is already revealed
    reveal = np.clip(d / 1.5 + 0.5, 0, 1)[..., None]
    img = c.img * reveal + B * (1 - reveal)
    if 0 < p:
        bw = 16 * u; band = np.clip(1 - np.abs(d) / bw, 0, 1)
        shifted = np.roll(img, int(-14 * u if not rtl else 14 * u), axis=1)
        glassy = np.clip(shifted * 1.18 + 0.06, 0, 1)
        img = img * (1 - band[..., None]) + glassy * band[..., None]
        core = np.clip(1 - np.abs(d) / (1.6 * u), 0, 1) * 0.9
        glow = np.exp(-np.abs(d) / (9 * u)) * 0.35
        img = img + (core + glow)[..., None] * (1 - img)
        tint = np.clip(1 - np.abs(d + 7 * u) / (2.5 * u), 0, 1) * 0.35
        img = img * (1 - tint[..., None]) + tint[..., None] * np.float32([0.55, 0.95, 0.8])
    c.img = img.astype(np.float32); c.m = c.m * reveal[..., 0]


# ---------- 74 hand-frame ----------
@effect('hand-frame', 'a magnifying glass rectangle stretched between your two pinching hands')
def fx_hand_frame(c, e):
    """zoom (inside the glass, 1.3), size (auto-lens size when no two hands are seen), path (auto | hands | lens)."""
    u = c.W / 1080.0; z = float(e.o.get('zoom', 1.3)); mode = str(e.o.get('path', 'auto'))
    def framing(hs):                                         # both hands up, side by side, far enough apart
        if len(hs) != 2: return False
        a = (hs[0][4] + hs[0][8]) / 2; b = (hs[1][4] + hs[1][8]) / 2; dx, dy = abs(b[0] - a[0]), abs(b[1] - a[1])
        return max(a[1], b[1]) < c.fy + c.fw * 3.0 and dy < 0.5 * dx and dx > c.fw * 1.2
    if 'mode' not in e.state:
        fr = _hand_frames(c, e, e.start, e.end); two = sum(1 for _, hs in fr if framing(hs))
        e.state['mode'] = 'hands' if mode == 'hands' or (mode == 'auto' and fr and two >= 0.35 * len(fr)) else 'lens'
    hs = _hands_at(c, e)
    if e.state['mode'] == 'hands' and framing(hs):
        a = (hs[0][4] + hs[0][8]) / 2; b = (hs[1][4] + hs[1][8]) / 2
        cx, cy = float(a[0] + b[0]) / 2, float(a[1] + b[1]) / 2
        w = float(np.linalg.norm(b - a)) * 0.92; ang = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
        ang = clamp(ang if abs(ang) < 90 else ang - 180 * np.sign(ang), -18, 18)
        h = max(58 * u, min(w * 0.36, 190 * u)); e.state['last'] = (cx, cy, w, h, ang); e.state['seen'] = c.lt
        k = clamp(c.lt / 0.12) * fade(c, e, 0.12)
    elif e.state['mode'] == 'hands':                         # hands lost for a moment: hold the glass, then fade it
        if 'last' not in e.state: return
        cx, cy, w, h, ang = e.state['last']; k = clamp(1 - (c.lt - e.state['seen']) / 0.15) * fade(c, e, 0.12)
    else:
        s = float(e.o.get('size', 1.0)); g = ease_out(c.lt / 0.6)
        cx, cy = c.fx, c.fy - c.fw * 0.08; w = c.fw * s * (0.9 + 1.7 * g); h = c.fw * s * 0.62; ang = -3.0
        k = clamp(c.lt / 0.12) * fade(c, e, 0.12)
    if k <= 0.01 or w < 20 * u: return
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    corners = [(cx + dx * ca - dy * sa, cy + dx * sa + dy * ca) for dx, dy in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2))]
    m = Image.new('L', (c.W, c.H), 0); ImageDraw.Draw(m).polygon(corners, fill=255)
    M = cv2.GaussianBlur(np.asarray(m, np.float32) / 255.0, (0, 0), 1.0)[..., None] * k
    mag = _zoom_about(c.img, z, cx, cy, c.W, c.H)
    mag = np.clip(mag * 1.05 + 0.025, 0, 1)
    yy = grid(c)[1]; sheen = np.clip(1 - (yy - (cy - h / 2)) / max(1, h * 0.55), 0, 1) * 0.10
    mag = mag + sheen[..., None] * (1 - mag)
    c.img = (c.img * (1 - M) + mag * M).astype(np.float32)
    lay = Image.new('RGBA', (c.W, c.H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.polygon(corners, outline=(255, 255, 255, 225), width=max(2, int(3 * u)))
    inset = [(x + (cx - x) * 0.012, y + (cy - y) * 0.05) for x, y in corners]
    d.line([inset[0], inset[3]], fill=(150, 235, 190, 150), width=max(1, int(2 * u)))
    d.line([inset[1], inset[2]], fill=(150, 235, 190, 150), width=max(1, int(2 * u)))
    comp(c, lay, 0, 0, k)


# ---------- 75 pocket-proof ----------
@effect('pocket-proof', 'a REAL proof card appears on your raised hand, then you throw it off screen')
def fx_pocket_proof(c, e):
    """images (folder with the REAL proof screenshot: a result, a payout, a review; never invented), at (video s it
    appears, default 25%), throw (video s it flies off, default 0.35 s before the end), size (card width, 0.3), tilt."""
    u = c.W / 1080.0; at = _vsec(e, 'at', 1, [e.d * 0.25])[0]; th = _vsec(e, 'throw', 1, [e.d - 0.35])[0]
    im = _media(e, 0)
    if im is None or c.lt < at: return
    cw = int(c.W * float(e.o.get('size', 0.3))); ch = int(cw * im.height / im.width) if im.width else cw
    ch = min(ch, int(cw * 1.5)); tilt = float(e.o.get('tilt', 8))
    card = cached(e, 'card', lambda: shadowed(_polaroid(im, cw, ch, max(5, int(9 * u))), int(14 * u), int(9 * u), 140))
    hs = _hands_at(c, e); up = [h for h in hs.values() if _raised(c, h)]
    if up:
        h = min(up, key=lambda h: h[9][1]); ax, ay = float(h[9][0]), float(h[9][1]) - card.height * 0.42
    else:
        side = -1 if c.fx > c.W * 0.5 else 1
        if c.fx - c.fw * 1.4 - cw > 0: side = -1
        ax = c.fx + side * (c.fw * 1.0 + cw * 0.62); ay = c.fy - c.fw * 0.2
    ax = clamp(ax, cw * 0.55, c.W - cw * 0.55); ay = clamp(ay, card.height * 0.45, c.H * 0.8)
    if 'pos' in e.state: ox, oy = e.state['pos']; ax, ay = ox * 0.55 + ax * 0.45, oy * 0.55 + ay * 0.45
    e.state['pos'] = (ax, ay)
    a = clamp((c.lt - at) / 0.15); rise = (1 - ease_out(a)) * (0 if up else c.H * 0.12)
    if c.lt < th:
        place(c, _blur(card, (1 - a) * 10 * u), ax, ay + rise, 0.85 + 0.15 * ease_out(a), tilt, a)
        return
    q = clamp((c.lt - th) / 0.28); qq = q ** 1.6; dirx = -1 if ax < c.W * 0.6 else 1
    x = ax + dirx * qq * c.W * 0.7; y = ay - qq * c.H * 0.55; r = tilt + dirx * -55 * qq
    cd = card if q < 0.05 else Image.fromarray((_motion_blur(to_np(card), dirx * 60 * u * q, -45 * u * q) * 255).astype(np.uint8))
    place(c, cd, x, y, 1.0, r, 1 - clamp((q - 0.7) / 0.3))


# ---------- 76 clap-wave ----------
@effect('clap-wave', 'on your clap a circle bursts out behind you revealing a wall of your reel covers')
def fx_clap_wave(c, e):
    """images (folder of the speaker's real reel covers; else frames of this video), at (video s of the clap; default: the frame
    the speaker's hands meet, else 30%), cols (4), speed (drift)."""
    u = c.W / 1080.0
    if 'at' not in e.state:
        t = _vsec(e, 'at', 1, [])
        if t: e.state['at'], e.state['ctr'] = t[0], None
        else:
            best = None
            for tt, hs in _hand_frames(c, e, e.start, e.end):
                if len(hs) == 2:
                    dd = float(np.linalg.norm(hs[0][9] - hs[1][9]))
                    if best is None or dd < best[0]: best = (dd, tt, (hs[0][9] + hs[1][9]) / 2)
            if best and best[0] < c.fw * 1.4: e.state['at'], e.state['ctr'] = best[1] - e.start, (float(best[2][0]), float(best[2][1]))
            else: e.state['at'], e.state['ctr'] = e.d * 0.3, None
    at = e.state['at']; q = (c.lt - at) / 0.38
    if q <= 0: return
    cols = int(e.o.get('cols', 4))
    def wall():
        cards = e.cards or []
        tw = int((c.W - (cols + 1) * 6 * u) / cols); th_ = int(tw * 16 / 9); rows = int(c.H * 1.25 / (th_ + 6 * u)) + 2
        im = Image.new('RGBA', (c.W, int(rows * (th_ + 6 * u))), (14, 14, 16, 255)); rnd = random.Random(5); order = list(range(len(cards)))
        for col in range(cols):
            rnd.shuffle(order)
            for r in range(rows):
                if not cards: break
                cd = cards[order[(r + col) % len(order)]]
                tile = Image.fromarray((_cover_np(cd, tw, th_) * 255).astype(np.uint8)).convert('RGBA')
                mk = Image.new('L', (tw, th_), 0); ImageDraw.Draw(mk).rounded_rectangle([0, 0, tw - 1, th_ - 1], int(10 * u), fill=255); tile.putalpha(mk)
                im.alpha_composite(tile, (int(6 * u + col * (tw + 6 * u)), int(r * (th_ + 6 * u) - (th_ / 2 if col % 2 else 0))))
        return to_np(im)
    Wl = cached(e, 'wall', wall)
    off = int((c.lt * float(e.o.get('speed', 0.03)) * c.H) % max(1, Wl.shape[0] - c.H))
    L = Wl[off:off + c.H]
    if L.shape[0] < c.H: L = np.concatenate([L, Wl[:c.H - L.shape[0]]], 0)
    ctr = e.state['ctr'] or (c.fx, c.fy + c.fw * 1.7)
    xx, yy = grid(c); dist = np.sqrt((xx - ctr[0]) ** 2 + (yy - ctr[1]) ** 2)
    R = ease_out(clamp(q)) * math.hypot(c.W, c.H) * 1.02
    circ = np.clip((R - dist) / (5 * u), 0, 1) * fade(c, e, 0.08)
    a = circ * (1 - c.m)
    c.img = (c.img * (1 - a[..., None]) + L[..., :3] * a[..., None]).astype(np.float32)
    if q < 1:
        ring = np.exp(-np.abs(dist - R) / (7 * u)) * (1 - q) * 0.7 * (1 - c.m)
        c.img = c.img + ring[..., None] * (1 - c.img)


# ---------- 77 ball-toss ----------
def _paper_ball(r):
    s = int(r * 2.6); S = s * 3; rnd = random.Random(11)
    im = Image.new('RGBA', (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(im); c0 = S / 2; R = r * 3
    pts = []
    for j in range(22):
        a = j / 22 * 2 * math.pi; rr = R * rnd.uniform(0.86, 1.04); pts.append((c0 + rr * math.cos(a), c0 + rr * math.sin(a)))
    d.polygon(pts, fill=(238, 238, 233, 255))
    for j in range(9):                                     # creases: facets in a lighter / darker grey
        a = rnd.uniform(0, 2 * math.pi); b = a + rnd.uniform(0.6, 1.4); m = rnd.uniform(0.15, 0.6) * R
        tri = [(c0 + m * math.cos(a), c0 + m * math.sin(a)), (c0 + R * 0.95 * math.cos(a), c0 + R * 0.95 * math.sin(a)),
               (c0 + R * 0.95 * math.cos(b), c0 + R * 0.95 * math.sin(b))]
        g = rnd.choice([(214, 214, 208, 255), (250, 250, 247, 255), (226, 226, 220, 255)]); d.polygon(tri, fill=g)
        d.line(tri[:2], fill=(180, 180, 175, 255), width=3)
    sh = Image.new('L', (S, S), 0); ImageDraw.Draw(sh).ellipse([c0 - R * 0.2, c0 - R * 0.2, c0 + R * 1.25, c0 + R * 1.25], fill=90)
    sh = sh.filter(ImageFilter.GaussianBlur(R * 0.35)); dark = Image.new('RGBA', (S, S), (60, 60, 60, 255)); dark.putalpha(sh)
    msk = im.split()[3]; tmp = Image.new('RGBA', (S, S), (0, 0, 0, 0)); tmp.alpha_composite(dark); tmp.putalpha(Image.fromarray(np.minimum(np.asarray(sh), np.asarray(msk))))
    im.alpha_composite(tmp)
    return shadowed(im.resize((s, s), Image.LANCZOS), max(2, int(r * 0.25)), int(r * 0.15), 90)


@effect('ball-toss', 'a paper ball flies up from your hand and the camera follows it into a white flash')
def fx_ball_toss(c, e):
    """at (video s of the toss, default 5%), up (rise time, 0.55 s), dive (camera follow, 0.25 s), flash (white fade-out, 0.25 s).
    Put it across a cut: the next shot comes out of the white."""
    u = c.W / 1080.0; at = _vsec(e, 'at', 1, [e.d * 0.05])[0]
    up = float(e.o.get('up', 0.55)); dive = float(e.o.get('dive', 0.25)); fl = float(e.o.get('flash', 0.25))
    scale = min(1.0, max(0.4, (e.d - at) / (up + dive + fl))); up, dive, fl = up * scale, dive * scale, fl * scale
    ball = cached(e, 'ball', lambda: _paper_ball(44 * u))
    if 'path' not in e.state:
        hs = _hands_at(c, e, e.start + at); hh = [h for h in hs.values()]
        if hh: h = min(hh, key=lambda h: h[9][1]); sx, sy = float(h[9][0]), float(h[9][1])
        else: sx, sy = clamp(c.fx + c.fw * 1.5, 60 * u, c.W - 60 * u), min(c.H * 0.9, c.fy + c.fw * 2.3)
        ax = clamp(sx - c.W * 0.06 * (1 if sx > c.fx else -1), 80 * u, c.W - 80 * u); ay = max(c.H * 0.12, c.fy - c.fw * 1.9)
        e.state['path'] = (sx, sy, ax, ay)
    sx, sy, ax, ay = e.state['path']; lt = c.lt - at
    if lt < 0: return
    t_d = up * 0.85; s = clamp(lt / up)
    bx = sx + (ax - sx) * s; by = sy + (ay - sy) * (1 - (1 - s) ** 2)
    if lt < t_d:
        place(c, ball, bx, by, 0.85 + 0.25 * s, -360 * s); return
    q = clamp((lt - t_d) / dive); qe = q * q
    if q < 1:
        place(c, ball, bx, by, 1.1, -360 * s)
        z = 1 + qe * 5.0
        img = _zoom_blur(c.img, z, bx, by, c.W, c.H, spread=0.25)
        img = _motion_blur(img, 0, -40 * u * math.sin(math.pi * q))
        c.img = (img * (1 - qe) + qe).astype(np.float32); c.m = c.m * (1 - q); return
    r = clamp((lt - t_d - dive) / fl)
    c.img = (c.img * ease_out(r) + (1 - ease_out(r))).astype(np.float32)


# ---------- 78 rewind ----------
@effect('rewind', 'the video plays backwards fast with ghosting and RGB split, back to the second you choose')
def fx_rewind(c, e):
    """from (video s to land on, default 0), src (a rendered pass to rewind THROUGH its effects; default the input),
    icon=1 (a small rewind mark top-left), split (RGB split strength, 1)."""
    u = c.W / 1080.0; src = e.o.get('src') or globals().get('FX_SRC'); frm = float(e.o.get('from', 0))
    if not src: return
    st = e.state
    if 'cap' not in st: st['cap'] = cv2.VideoCapture(src); st['fps'] = st['cap'].get(cv2.CAP_PROP_FPS) or 30.0
    p = clamp(c.lt / max(0.1, e.d - 1.0 / c.fps)); span = max(0.0, e.start - frm)
    def grab(ts):
        st['cap'].set(cv2.CAP_PROP_POS_FRAMES, max(0, int(round(ts * st['fps']))))
        ok, fr = st['cap'].read()
        if not ok: return None
        return cv2.resize(cv2.cvtColor(fr, cv2.COLOR_BGR2RGB), (c.W, c.H), interpolation=cv2.INTER_AREA).astype(np.float32) / 255.0
    ts = e.start - span * (p ** 1.5); a = grab(ts)
    if a is None: return
    speed = 1.5 * span * p ** 0.5 / max(0.1, e.d)               # video seconds per real second right now
    b = grab(ts + min(0.5, speed / c.fps * 2.0))
    if b is not None: a = a * 0.68 + b * 0.32
    k = float(e.o.get('split', 1.0)) * (0.35 + 0.65 * math.sin(math.pi * min(1.0, p * 1.2))) * (1 - clamp((p - 0.92) / 0.08))
    sx = int(9 * u * k)
    if sx: a = np.stack([np.roll(a[..., 0], sx, 1), a[..., 1], np.roll(a[..., 2], -sx, 1)], -1)
    rnd = random.Random(int(c.t * 1000))
    for _ in range(int(2 + 3 * k)):
        y0 = rnd.randint(0, c.H - 2); hgt = rnd.randint(int(6 * u), int(40 * u)); dx = int(rnd.uniform(-28, 28) * u * k)
        a[y0:y0 + hgt] = np.roll(a[y0:y0 + hgt], dx, 1)
    a[::3] *= 1 - 0.07 * k
    c.img = np.clip(a, 0, 1).astype(np.float32); c.m = np.zeros_like(c.m)
    if str(e.o.get('icon', '0')) in ('1', 'yes', 'true'):
        ic = cached(e, 'icon', lambda: text_img('\u25c0\u25c0', 56 * u, 'ui', (255, 255, 255), shadow=4))
        comp(c, ic, 40 * u, 60 * u, 0.9 if int(c.t * 4) % 2 == 0 else 0.55)


# ---------- 79 list-title ----------
@effect('list-title', 'a fixed list title ("10 new video effects") on top + a small "01 name" index label that swaps per item')
def fx_list_title(c, e):
    """title (lines with |, ~word~ = yellow; default '~10~ new video effects|claude can create'), items ('01 air marker|02 ...'),
    at (video s per item), y (label height, 0-1; default under the chest), title_y (0.04), size, notitle=1."""
    u = c.W / 1080.0; size = float(e.o.get('size', 1.0))
    tl = (e.o.get('title') or '~10~ new video effects|claude can create').split('|')
    items = [x for x in (e.o.get('items') or '').split('|') if x.strip()]
    if str(e.o.get('notitle', '0')) not in ('1', 'yes'):
        def title():
            ims = [_tt(s, 50 * u * size, 'gst', shadow=int(9 * u)) for s in tl]
            Wt = max(i.width for i in ims); Ht = int(sum(i.height * 0.62 for i in ims) + ims[-1].height * 0.4)
            out = Image.new('RGBA', (Wt, Ht), (0, 0, 0, 0)); y = 0
            for i in ims: out.alpha_composite(i, ((Wt - i.width) // 2, int(y))); y += i.height * 0.62
            return out
        ti = cached(e, 'title', title)
        ty = c.H * float(e.o.get('title_y', 0.035))
        _scrim(c, e, ty + ti.height * 1.1, 0.8 * fade(c, e, 0.15))
        comp(c, ti, (c.W - ti.width) / 2, ty, fade(c, e, 0.15))
    if not items: return
    times = _vsec(e, 'at', len(items), [e.d * j / len(items) for j in range(len(items))])
    j = max([i for i, t in enumerate(times) if t <= c.lt], default=-1)
    if j < 0: return
    def lab(s):
        tok = s.split(' ', 1); num, name = (tok[0], tok[1]) if len(tok) == 2 and tok[0].isdigit() else ('', s)
        n_im = text_img(num, 30 * u * size, 'gst', GST_YEL, shadow=int(5 * u)) if num else None
        w_im = text_img(name, 74 * u * size, 'gstb', (255, 255, 255), shadow=int(8 * u))
        pad = int(74 * u * size * 0.2 + int(8 * u) * 2.5) + 4; npad = int(30 * u * size * 0.2 + int(5 * u) * 2.5) + 4 if n_im else 0
        Wl = (n_im.width - 2 * npad + 8 * u if n_im else 0) + w_im.width; out = Image.new('RGBA', (int(Wl), w_im.height), (0, 0, 0, 0))
        x = 0
        if n_im: out.alpha_composite(n_im, (0, int(w_im.height * 0.56 - n_im.height / 2))); x = int(n_im.width - 2 * npad + 8 * u)
        out.alpha_composite(w_im, (x - (pad - npad if n_im else 0), 0)); return out
    li = cached(e, f'lab{j}', lambda: lab(items[j]))
    ly = c.H * float(e.o['y']) if 'y' in e.o else clamp(c.fy + c.fw * 2.35, c.H * 0.55, c.H * 0.86)
    k = clamp((c.lt - times[j]) / 0.15); nxt = times[j + 1] if j + 1 < len(times) else e.d
    ko = clamp((nxt - c.lt) / 0.08) if j + 1 < len(times) else fade(c, e, 0.12)
    place(c, _blur(li, (1 - k) * 8 * u), c.W / 2, ly + (1 - ease_out(k)) * 14 * u, 1.0, 0, k * ko)


# sound cues
if 'SFX_CUES_FN' in globals():
    SFX_CUES_FN.update({'screen-dive': _cues_simple('whoosh', 0.45, 'at'), 'glass-swipe': _cues_simple('whoosh', 0.4, 'at'),
                        'ball-toss': _cues_simple('whoosh', 0.45, 'at'), 'rewind': _cues_simple('whoosh', 0.5),
                        'clap-wave': _cues_simple('whoosh', 0.35, 'at'), 'finger-tags': _cues_simple('pop', 0.3, 'at'),
                        'pocket-proof': _cues_simple('pop', 0.4, 'at'), 'face-lock': _cues_simple('click', 0.3),
                        'air-marker': _cues_simple('whoosh', 0.2, 'at')})

SAHAV_FX.update({'air-marker': '69 Air Marker', 'screen-dive': '70 Screen Dive', 'finger-tags': '71 Finger Tags',
                 'face-lock': '72 Face Lock', 'glass-swipe': '73 Glass Swipe', 'hand-frame': '74 Hand Frame',
                 'pocket-proof': '75 Pocket Proof', 'clap-wave': '76 Clap Wave', 'ball-toss': '77 Ball Toss',
                 'rewind': '78 Rewind', 'list-title': '79 List Title'})
for _k, _n in SAHAV_FX.items():
    if _k in EFFECTS and not EFFECTS[_k][1].startswith('[SahavEffects'):
        EFFECTS[_k] = (EFFECTS[_k][0], f'[SahavEffects {_n}] ' + EFFECTS[_k][1])
