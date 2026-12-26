# ---------- SahavEffects · Key Words pack (our own effects) ----------
# SahavEffects = every effect we built ourselves (this file + the Launch pack in fx_builds.py, #52-68). They
# carry the Sahav name; third-party packs (Vibha's 1-51) keep their own credit.
# Loaded into fx.py's globals (after every other pack).
# The look: no caption stream. A tiny letter-spaced label (the phrase, shortened) + one or two big two-tone key words
# (white + muted periwinkle) that blur in on their spoken onset, and the key word acted out on the picture.
#   key-words     label + two-tone key words (strike, glass, dark, defocus, rise, fan, right column)
#   name-wall     rows of a name drifting behind you on a dark frame, swapping on the next name
#   word-texture  a wall of one tiny word ("edit edit edit") behind you
#   melt          the whole frame ripples like liquid ("slop", "mess")
#   stand-out     your shot shrinks into an outlined card on a dark blurred room ("stands out")
#   whip-flare    whip blur -> black frame with a flare -> blur resolves (the one big section change)
#   chat-prompt   a small chat window born between your hands flies to full screen, a slash menu, your prompt types
#   poll          an Instagram-style poll sticker, a touch dot taps your pick
#   carousel-phone  a tilted phone slides up with a carousel swiping, the label column flips to the right
#   views-jump    "this" reel with its views -> an arrow draws -> "that" reel, the big number blurs in (REAL numbers only)
#   studio-panel  your shot drops into a dark app window: a checklist ticks while a playhead runs a timeline
#   follow-card   a profile card pops, Follow flips to Following, "follow me" rises from behind it, a tilted handle tag
#   comment-box look=light   light comment bar under a label types the word, posts, the reply drops in under it
# Rule: words on screen are the speaker's own words, real names or real numbers. Never invent quotes, prompts or counts.

FAB_WHITE, FAB_ACC, FAB_INK = (255, 255, 255), (169, 182, 214), (24, 24, 28)
_ACC = [None]   # per-effect accent override: option color=#hex on key-words / name-wall / room-out 


def _acc():
    return _ACC[0] or FAB_ACC
FONT['fab'] = FONT['ui']; WGHT['fab'] = (32, 680)        # key words: Inter semibold, tight
FONT['fabl'] = FONT['ui']; WGHT['fabl'] = (24, 620)      # label caps
FONT['fabx'] = FONT['ui']; WGHT['fabx'] = (32, 900)      # walls: Inter black
ALIASES.update({'fable': 'key-words', 'fable-words': 'key-words', 'label-words': 'key-words', 'keywords': 'key-words', 'sahav-words': 'key-words',
                'namewall': 'name-wall', 'name-rows': 'name-wall', 'texture': 'word-texture', 'word-wall': 'word-texture',
                'liquid': 'melt', 'ripple': 'melt', 'slop': 'melt', 'standout': 'stand-out', 'pop-out': 'stand-out',
                'whip': 'whip-flare', 'flare': 'whip-flare', 'chat': 'chat-prompt', 'prompt': 'chat-prompt',
                'vote': 'poll', 'ig-carousel': 'carousel-phone', 'carousel-post': 'carousel-phone', 'views': 'views-jump',
                'before-after-views': 'views-jump', 'studio': 'studio-panel', 'app-panel': 'studio-panel',
                'follow-me': 'follow-card', 'profile-card': 'follow-card'})
CARD_FX = tuple(CARD_FX) + ('key-words', 'carousel-phone', 'views-jump')


def _vsec(e, key, n, default):
    """Option holding video seconds 'a|b|c' -> list of local seconds (relative to the effect start)."""
    v = [x for x in str(e.o.get(key, '')).split('|') if x.strip()]
    out = [float(x) - e.start for x in v]
    return (out + default[len(out):])[:n] if n else out


def _blur(im, r):
    return im.filter(ImageFilter.GaussianBlur(r)) if r > 0.3 else im


def _alpha(im, a):
    if a >= 0.999: return im
    im = im.copy(); im.putalpha(im.split()[3].point(lambda v: int(v * a))); return im


def fab_label(s, size, alpha=0.95, fill=FAB_WHITE):
    im = tracked(s.upper(), size * 1.18, 'fabl', fill, size * 0.3)
    return shadowed(_alpha(im, alpha), max(3, int(size * 0.3)), 2, 190)


def _scrim(c, e, y1, k):
    """Soft dark gradient from the top down to y1 when the room behind the words is bright."""
    if 'scrim' not in e.state:
        reg = c.img[: max(2, int(y1)), :]; lum = float((reg @ np.float32([0.299, 0.587, 0.114])).mean())
        e.state['scrim'] = clamp((lum - 0.3) * 1.5, 0, 0.6) if str(e.o.get('scrim', 'auto')) == 'auto' else float(e.o['scrim'])
    st = e.state['scrim'] * k
    if st <= 0.01: return
    yy = np.arange(c.H, dtype=np.float32)[:, None]
    g = np.clip(1 - yy / max(1.0, y1 * 1.25), 0, 1) ** 0.9 * st
    c.img *= (1 - g)[..., None]


def _band(c, e, need_h):
    """Where the word block goes, decided once on the first frame: above the head (behind the hair) when there is
    room, else below the chin in front. Returns (y, scale, behind)."""
    if 'band' not in e.state:
        u = c.W / 1080.0; top = c.H * 0.045; head_top = c.fy - c.fw * float(e.o.get('hair', 1.3))
        avail = head_top - top - 10 * u
        if 'y' in e.o: e.state['band'] = (c.H * float(e.o['y']), 1.0, True)
        elif avail >= need_h * 0.72: e.state['band'] = (top, min(1.0, avail / need_h), True)
        else:
            y = c.fy + c.fw * 1.05; sc = min(1.0, (c.H * 0.93 - y) / need_h)
            e.state['band'] = (y, max(0.6, sc), False)
    return e.state['band']


def _parse_line(s, i, n_lines, single):
    """'AI ~slop~' -> [(word, accent?)]. Without '~' marks: line 1+ is accent; a single 2-word line accents word 2."""
    if '~' in s:
        out = []
        for j, p in enumerate(s.split('~')):
            if p.strip(): out.append((p.strip(), bool(j % 2)))
        return out
    if single and len(s.split()) == 2:
        a, b = s.split(); return [(a, False), (b, True)]
    return [(s, i % 2 == 1)]


def fab_line(parts, size, kind='fab', glass=False):
    segs = []
    for w, acc in parts:
        segs.append(text_img(w, size, kind, _acc() if acc else FAB_WHITE, shadow=int(size * 0.05)))
    pad = int(size * 0.2 + int(size * 0.05) * 2.5) + 4; gap = int(size * 0.22)
    W_ = sum(s.width - 2 * pad for s in segs) + gap * (len(segs) - 1) + 2 * pad; H_ = max(s.height for s in segs)
    im = Image.new('RGBA', (W_, H_), (0, 0, 0, 0)); x = 0
    for s in segs: im.alpha_composite(s, (x, (H_ - s.height) // 2)); x += s.width - 2 * pad + gap
    return im


def _glass_word(c, im, x, y, alpha):
    """Frosted / embossed glass text: the blurred room shows through the letters, lit rim.."""
    a = to_np(im)[..., 3]; h, w = a.shape; x, y = int(x), int(y)
    x0, y0, x1, y1 = max(0, x), max(0, y), min(c.W, x + w), min(c.H, y + h)
    if x1 <= x0 or y1 <= y0: return
    A = a[y0 - y:y1 - y, x0 - x:x1 - x]
    reg = c.img[y0:y1, x0:x1]
    bl = cv2.GaussianBlur(np.ascontiguousarray(reg), (0, 0), max(3, c.W // 90))
    bl = np.clip(bl * 0.85 + 0.22, 0, 1)
    er = cv2.erode(A, np.ones((3, 3), np.uint8)); rim = np.clip(A - er, 0, 1)
    sh = np.roll(A, (int(c.W * 0.004), int(c.W * 0.004)), (0, 1)) * (1 - A)
    m = c.m[y0:y1, x0:x1]
    k = (A * alpha * (1 - m))[..., None]; r_ = (rim * 0.8 * alpha * (1 - m))[..., None]; s_ = (sh * 0.35 * alpha * (1 - m))[..., None]
    reg[:] = reg * (1 - s_) ; reg[:] = reg * (1 - k) + bl * k; reg[:] = reg * (1 - r_) + 1.0 * r_


def fab_block(c, e, lines, times, x, y, size, align='left', glass_first=False, behind=True, label=None, label_t=0.0,
              t_out=None, rise=None, strike=None, alpha=1.0, blur_in=0.25, max_blur=None):
    """Draw a key-words block: label + lines, each line blurring in at its time. Returns the bbox (x0, y0, x1, y1)."""
    u = c.W / 1080.0; t_out = e.d - 0.2 if t_out is None else t_out
    out_k = clamp((e.d - c.lt) / 0.2) if c.lt > t_out else 1.0
    out_b = (1 - out_k) * 14 * u
    yy = y; x0 = x1 = x; bb = [x, y, x, y]
    if label:
        lk = clamp((c.lt - label_t) / 0.2)
        if lk > 0:
            li = fab_label(label, 27 * u * size)
            lx = x if align == 'left' else x - li.width
            comp(c, _blur(li, (1 - lk) * 6 * u + out_b), lx, yy, alpha * lk * out_k, behind=False)
            bb = [min(bb[0], lx), yy, max(bb[2], lx + li.width), yy + li.height]
        yy += 42 * u * size
    single = len(lines) == 1
    for i, (ln, t0) in enumerate(zip(lines, times)):
        small = ln.startswith('^')
        if small:
            im = cached(e, ('L', i, size), lambda ln=ln: fab_label(ln[1:], 26 * u * size, 0.8))
        else:
            im = cached(e, ('W', i, size), lambda ln=ln, i=i: fab_line(_parse_line(ln, i, len(lines), single), 118 * u * size))
        k = clamp((c.lt - t0) / blur_in)
        if k > 0:
            mb = max_blur if max_blur is not None else 16 * u
            bl = (1 - ease_out(k)) * mb + out_b
            dy = (1 - ease_out(k)) * 14 * u
            lx = x if align == 'left' else x - im.width
            py = yy + dy
            if rise is not None and i == 0:
                ry0, rk = rise; py = ry0 + (py - ry0) * ease_inout(rk)
            if glass_first and i == 0 and not small:
                _glass_word(c, _blur(im, bl), lx, py, alpha * min(1.0, k * 1.5) * out_k)
            else:
                comp(c, _blur(im, bl), lx, py, alpha * min(1.0, k * 1.6) * out_k, behind=behind)
            if strike is not None and i == len(lines) - 1 and c.lt > strike:
                sk = ease_out((c.lt - strike) / 0.15); pad = int(size * 22 * u)
                sl = Image.new('RGBA', (im.width, im.height), (0, 0, 0, 0)); sd = ImageDraw.Draw(sl)
                sy = im.height * 0.55; sd.line([(pad, sy), (pad + (im.width - 2 * pad) * sk, sy)], fill=rgb(e.o.get('strike_color'), (255, 255, 255)) + (235,), width=max(2, int(7 * u * size)))
                comp(c, sl, lx, py, alpha * out_k, behind=behind)
            bb = [min(bb[0], lx), bb[1], max(bb[2], lx + im.width), py + im.height]
        yy += (im.height * (0.62 if small else 0.78))
    return bb


def _darken_bg(c, k, amt=0.55, person=0.15):
    f = 1 - k * (amt * (1 - c.m) + person * c.m)
    c.img *= f[..., None]


def _defocus(c, k, r=None):
    if k <= 0.01: return
    r = (r or c.W / 70) * k
    c.img = cv2.GaussianBlur(c.img, (0, 0), max(0.5, r))


@effect('key-words', 'Key Words: a tiny label + big two-tone key words that blur in on their words (no captions)')
def fx_fable_words(c, e):
    """text: lines with '|', '~word~' = accent, '^LINE' = small caps line. label: caps label. at: video seconds per line.
    Options: strike (video s, or 1 = after the last word), look=glass (first line frosted), dark=1 (darken the frame),
    defocus=1 (you go out of focus behind the words), kicker (small caps above the first word), rise=1 (first line
    starts behind your head, then rises to its slot), fan=1 (3 of your reel covers fan out on the right),
    align=right (column on the right), y (0-1 top of the block), size (scale), front=1 (words in front of you)."""
    u = c.W / 1080.0
    lines = [l for l in str(e.o.get('text', 'key ~word~')).split('|') if l.strip()]
    kick = e.o.get('kicker')
    if kick: lines = ['^' + kick] + lines
    n = len(lines)
    times = _vsec(e, 'at', n, [0.15 + 0.35 * i for i in range(n)])
    if kick and 'at' in e.o and len(str(e.o['at']).split('|')) == n - 1: times = [_vsec(e, 'at', 0, [])[0] - 0.05] + _vsec(e, 'at', n - 1, [])
    label_t = float(e.o['label_at']) - e.start if 'label_at' in e.o else 0.0
    size = float(e.o.get('size', 1.0)); align = e.o.get('align', 'left')
    on = lambda key: str(e.o.get(key, '0')).lower() in ('1', 'true', 'yes')
    k_win = ramp(c, e, 0.25, 0.2)
    if on('dark'):
        _darken_bg(c, k_win, 0.5, 0.25)
    if on('defocus'):
        t1 = times[0]; dk = clamp((c.lt - t1 + 0.1) / 0.35) * clamp((e.d - c.lt - 0.1) / 0.3)
        _defocus(c, dk)
    x = c.W * (0.075 if align == 'left' else 0.925)
    single = len(lines) == 1
    need = (42 * u * size if e.o.get('label') else 0) + sum(
        (40 * u * size) if l.startswith('^') else fab_line(_parse_line(l, i, n, single), 118 * u * size).height * 0.78
        for i, l in enumerate(lines)) if 'need' not in e.state else e.state['need']
    e.state['need'] = need
    y, sc, behind_ok = _band(c, e, need); size *= sc
    if behind_ok: _scrim(c, e, y + need * sc, k_win)
    strike = e.o.get('strike')
    if strike is not None:
        strike = (times[-1] + 0.45) if str(strike) in ('1', 'true', 'yes') else float(strike) - e.start
    rise = None
    if on('rise'):
        rk = clamp((c.lt - times[0] - 0.22) / 0.3)
        rise = (c.fy - c.fw * 0.2, rk)
    fab_block(c, e, lines, times, x, y, size, align=align, glass_first=(e.o.get('look') == 'glass'),
              behind=(behind_ok and not on('front')), label=e.o.get('label'), label_t=label_t, strike=strike, rise=rise,
              max_blur=(38 * u if on('defocus') else None), blur_in=(0.45 if on('defocus') else 0.25))
    if on('fan') and e.cards:
        cw = int(c.W * 0.17); ft = times[0] - 0.1
        for j in range(3):
            fk = ease_back((c.lt - ft - j * 0.12) / 0.3)
            if fk <= 0: continue
            im = cached(e, ('fan', j), lambda j=j: card(vary(e.cards[j % len(e.cards)], j), cw, 0.08))
            place(c, im, c.W * (0.70 + 0.09 * j), c.H * (0.105 + 0.012 * j), 0.6 + 0.4 * fk, (8 - 8 * j), fade(c, e) * clamp(fk * 2))


@effect('name-wall', 'rows of a name drift behind you on a dark frame and swap on the next name (text="FIRST|NAME", swap="NEXT|NAME")')
def fx_name_wall(c, e):
    u = c.W / 1080.0; k = ramp(c, e, 0.12, 0.15)
    sw = float(e.o['swap_at']) - e.start if 'swap_at' in e.o else (e.d * 0.5 if e.o.get('swap') else 1e9)
    toks = str(e.o.get('swap') if (e.o.get('swap') and c.lt >= sw) else e.o.get('text', 'NAME')).split('|')
    part = _vsec(e, 'mix_at', 1, [1e9])[0]   # optional: second token joins at its spoken word (e.g. "5.2")
    _darken_bg(c, k, float(e.o.get('dim', 0.86)), 0.0)
    rows = int(e.o.get('rows', 7)); size = c.H / rows * 0.92
    styles = ('solid', 'outline', 'solid', 'acc', 'outline', 'solid', 'outline')
    for r in range(rows):
        tok = toks[r % len(toks)] if (len(toks) > 1 and c.lt >= part) or c.lt >= sw else toks[0]
        st = styles[r % len(styles)]
        def mk(tok=tok, st=st):
            f = font('fabx', size); seg = tok + '  '
            sw_ = int(f.getlength(seg)); reps = int(c.W * 2.2 / max(1, sw_)) + 2
            s = seg * reps; bb = f.getbbox(s)
            im = Image.new('RGBA', (bb[2] - bb[0] + 20, int(size * 1.1)), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
            if st == 'outline':
                d.text((10 - bb[0], -bb[1] + size * 0.04), s, font=f, fill=(0, 0, 0, 0), stroke_width=max(2, int(size * 0.022)), stroke_fill=(235, 235, 240, 200))
            else:
                d.text((10 - bb[0], -bb[1] + size * 0.04), s, font=f, fill=(_acc() if st == 'acc' else (245, 245, 248)) + (255,))
            return im, sw_
        im, period = cached(e, ('row', r, tok, st), mk)
        sp = (40 + 25 * (r % 3)) * u * (1 if r % 2 else -1)
        off = (c.lt * sp) % period
        xr = -period + off if sp > 0 else -off
        swk = clamp((c.lt - sw) / 0.12) if c.lt >= sw else 1.0
        comp(c, im, xr, r * c.H / rows + (1 - swk) * size * 0.2, k * (0.3 + 0.7 * swk), behind=True)


@effect('word-texture', 'a wall of one tiny word ("edit edit edit") fills the room behind you')
def fx_word_texture(c, e):
    u = c.W / 1080.0; word = e.o.get('text', 'edit'); sz = float(e.o.get('size', 34)) * u
    col = rgb(e.o.get('color'), (238, 238, 242)); a = float(e.o.get('alpha', 0.55))
    def mk():
        f = font('fab', sz); seg = word + '   '; step = f.getlength(seg); rh = sz * 1.35
        im = Image.new('RGBA', (int(c.W + step * 2), int(c.H)), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        for r in range(int(c.H / rh) + 1):
            x = -(r % 2) * step / 2
            while x < im.width: d.text((x, r * rh), word, font=f, fill=col + (255,)); x += step
        return im, rh
    im, rh = cached(e, 'tex', mk)
    out = fade(c, e, 0.25); L = to_np(im)
    rows_on = clamp(c.lt / 0.45)  # rows appear top to bottom
    lim = int(c.H * rows_on)
    if lim <= 0: return
    L = L.copy(); L[lim:, :, 3] = 0
    drift = (c.lt * 14 * u) % (font('fab', sz).getlength(word + '   '))
    comp(c, L, -drift, 0, a * out, behind=True)


@effect('melt', 'the whole frame ripples like liquid, as if it melts ("slop", "mess")')
def fx_melt(c, e):
    p = clamp(c.lt / max(0.1, e.d)); amp = float(e.o.get('amp', 0.035)) * c.W * ease_inout(p) ** 1.2
    if amp < 0.3: return
    xx, yy = grid(c); t = c.lt
    dx = amp * np.sin(yy / (c.H * 0.045) + t * 9) + amp * 0.5 * np.sin(yy / (c.H * 0.013) - t * 14)
    dy = amp * 0.7 * np.sin(xx / (c.W * 0.06) + t * 7) + amp * 0.9 * p * np.sin(xx / (c.W * 0.21))
    mx, my = (xx + dx).astype(np.float32), (yy + dy).astype(np.float32)
    c.img = cv2.remap(c.img, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    c.m = cv2.remap(c.m, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)


@effect('stand-out', 'your shot shrinks into an outlined card on a dark blurred room ("stands out")')
def fx_stand_out(c, e):
    u = c.W / 1080.0
    k = ease_out(c.lt / 0.25) * (ease_out((e.d - c.lt) / 0.25) if str(e.o.get('back', '1')) not in ('0', 'no') else 1.0)
    if k <= 0: return
    s = 1 - (1 - float(e.o.get('scale', 0.68))) * k
    small = cv2.resize(c.img, (c.W // 14, c.H // 14), interpolation=cv2.INTER_AREA)
    bg = cv2.GaussianBlur(cv2.resize(small, (c.W, c.H), interpolation=cv2.INTER_LINEAR), (0, 0), 10) * (1 - 0.55 * k)
    iw, ih = int(c.W * s), int(c.H * s); inset = cv2.resize(c.img, (iw, ih), interpolation=cv2.INTER_AREA)
    rr = c.W * 0.035 * k + 1
    m = to_np(rrect(iw, ih, rr, (255, 255, 255, 255)))[..., 3:4]
    x0, y0 = (c.W - iw) // 2, int((c.H - ih) * float(e.o.get('y', 0.38)))
    out = bg.copy(); reg = out[y0:y0 + ih, x0:x0 + iw]; reg[:] = reg * (1 - m) + inset * m
    c.img = out.astype(np.float32)
    mm = np.zeros_like(c.m); mm[y0:y0 + ih, x0:x0 + iw] = cv2.resize(c.m, (iw, ih)) * m[..., 0]; c.m = mm
    c.fx, c.fy, c.fw = x0 + c.fx * s, y0 + c.fy * s, c.fw * s
    ol = Image.new('RGBA', (iw + 8, ih + 8), (0, 0, 0, 0))
    ImageDraw.Draw(ol).rounded_rectangle([2, 2, iw + 5, ih + 5], int(rr + 2), outline=(235, 238, 245, int(200 * k)), width=max(2, int(4 * u)))
    comp(c, ol, x0 - 4, y0 - 4)
    lab = e.o.get('label'); word = e.o.get('text')
    by = y0 + ih + 24 * u
    if lab:
        li = cached(e, 'lab', lambda: fab_label(lab, 27 * u))
        comp(c, li, c.W * 0.075, by, k * clamp((c.lt - 0.1) / 0.2))
    if word:
        wt = _vsec(e, 'at', 1, [0.45])[0]; wk = clamp((c.lt - wt) / 0.3)
        if wk > 0:
            wi = cached(e, 'word', lambda: fab_line(_parse_line(word, 0, 1, True), 100 * u))
            comp(c, _blur(wi, (1 - wk) * 14 * u), c.W * 0.06, by + 36 * u + (1 - ease_out(wk)) * 60 * u, k * wk)


@effect('whip-flare', 'whip blur into a black frame with a small light flare, then the next shot blurs into focus')
def fx_whip_flare(c, e):
    """at = video second where the black frame lands (default: middle of the window), dur = length (default 0.55 s)."""
    dur = float(e.o.get('dur', min(e.d, 0.55)))
    mid = _vsec(e, 'at', 1, [e.d / 2])[0]
    p = (c.lt - (mid - dur * 0.51)) / dur
    if p < 0 or p > 1: return
    u = c.W / 1080.0
    if p < 0.42:
        q = ease_out(p / 0.42) if False else (p / 0.42) ** 1.6
        n = int(2 + q * c.W * 0.22) | 1
        ker = np.zeros((1, n), np.float32); ker[0, :] = 1.0 / n
        shiftx = q * c.W * 0.35
        M = np.float32([[1, 0, -shiftx], [0, 1, 0]])
        im = cv2.warpAffine(c.img, M, (c.W, c.H), borderMode=cv2.BORDER_REFLECT)
        c.img = cv2.filter2D(im, -1, ker, borderType=cv2.BORDER_REFLECT) * (1 - 0.85 * q)
        c.m = c.m * (1 - q)
    elif p < 0.6:
        q = (p - 0.42) / 0.18
        c.img = np.zeros_like(c.img) + np.float32([0.02, 0.03, 0.035])
        xx, yy = grid(c)
        fx_, fy_ = c.W * 0.22, c.H * 0.82
        d = np.sqrt(((xx - fx_) / (c.W * 0.10)) ** 2 + ((yy - fy_) / (c.W * 0.05)) ** 2)
        streak = np.exp(-np.abs(yy - fy_) / (c.W * 0.006)) * np.exp(-np.abs(xx - fx_) / (c.W * 0.28))
        fl = (np.exp(-d * 1.6) * 0.9 + streak * 0.6) * math.sin(math.pi * q)
        c.img = np.clip(c.img + fl[..., None] * np.float32([1.0, 0.86, 0.68]), 0, 1).astype(np.float32)
        c.m = c.m * 0
    else:
        q = 1 - (p - 0.6) / 0.4
        q = q ** 1.4
        if q > 0.02:
            n = int(2 + q * c.W * 0.16) | 1
            ker = np.zeros((1, n), np.float32); ker[0, :] = 1.0 / n
            M = np.float32([[1, 0, q * c.W * 0.18], [0, 1, 0]])
            im = cv2.warpAffine(c.img, M, (c.W, c.H), borderMode=cv2.BORDER_REFLECT)
            c.img = cv2.filter2D(im, -1, ker, borderType=cv2.BORDER_REFLECT) * (1 - 0.5 * q)


# ---------- chat-prompt ----------
def _spark(size, col=(217, 119, 87)):
    s = int(size); im = Image.new('RGBA', (s, s), (0, 0, 0, 0)); d = ImageDraw.Draw(im); h = s / 2
    for j in range(8):
        a = j * math.pi / 4; r = h * (0.95 if j % 2 == 0 else 0.7)
        d.line([(h, h), (h + r * math.cos(a), h + r * math.sin(a))], fill=col + (255,), width=max(2, int(s * 0.13)))
    return im


def chat_screen(c, e, lt):
    """The full-frame chat app at local time lt (since it became full screen)."""
    u = c.W / 1080.0 * float(e.o.get('ui_scale', 1.6)); W, H = c.W, c.H
    bg, side, ink, grey, acc = (247, 244, 238), (238, 234, 226), (34, 32, 30), (140, 136, 128), (217, 119, 87)
    im = Image.new('RGBA', (W, H), bg + (255,)); d = ImageDraw.Draw(im)
    sw = int(W * 0.2)
    d.rectangle([0, 0, sw, H], fill=side + (255,))
    for j, col in enumerate(((237, 106, 94), (245, 191, 79), (98, 197, 84))):
        d.ellipse([22 * u + j * 26 * u, 24 * u, 38 * u + j * 26 * u, 40 * u], fill=col + (255,))
    d.text((sw + 26 * u, 32 * u), e.o.get('crumb', 'Reels  /  New chat'), font=font('uim', 22 * u), fill=grey + (255,), anchor='lm')
    rows = ['New chat', 'Chats', 'Projects', '', 'Reels'] + ['—'] * 26
    for j, r in enumerate(rows):
        y = 80 * u + j * 36 * u
        if r == '—': d.rounded_rectangle([20 * u, y, 20 * u + sw * (0.45 + 0.4 * ((j * 37) % 7) / 7), y + 10 * u], 5 * u, fill=(214, 209, 200, 255))
        elif r: d.text((22 * u, y), r, font=font('uim', 20 * u), fill=(ink if r != 'Reels' else acc) + (255,))
    cx = sw + (W - sw) / 2
    prompt = str(e.o.get('text', 'your real prompt here'))
    cmd = str(e.o.get('cmd', '/effects'))
    menu = [m.split('::') for m in str(e.o.get('menu', cmd + '::Add video effects to a talking-head reel|/video-first-cut::Clean first cut from raw clips|/seo-metadata::Title, tags and chapters')).split('|')]
    cps = float(e.o.get('cps', 45))
    t_menu, t_cmd = 0.05, 0.12
    t_prompt = t_cmd + 0.03 * len(cmd) + 0.12
    t_send = t_prompt + len(prompt) / cps + 0.3
    typed_cmd = cmd[:int(clamp((lt - t_cmd) / (0.03 * len(cmd))) * len(cmd) + 1e-3)] if lt >= t_cmd else '/'
    typed = prompt[:int(clamp((lt - t_prompt) / max(0.05, len(prompt) / cps)) * len(prompt) + 1e-3)] if lt >= t_prompt else ''
    bx0, bx1 = sw + 40 * u, W - 40 * u; fw_ = font('uim', 34 * u)
    def wrap(txt, maxw):
        out, cur = [], ''
        for w in txt.split(' '):
            tt = (cur + ' ' + w).strip()
            if fw_.getlength(tt) > maxw and cur: out.append(cur); cur = w
            else: cur = tt
        if cur: out.append(cur)
        return out
    if lt < t_send:
        title = e.o.get('title', 'What are we making today?')
        sk = _spark(46 * u); tw = font('uib', 34 * u).getlength(title)
        ty = H * 0.36
        im.alpha_composite(sk, (int(cx - tw / 2 - 58 * u), int(ty - 23 * u)))
        d.text((cx - tw / 2, ty), title, font=font('uib', 34 * u), fill=ink + (255,), anchor='lm')
        lines = wrap(cmd + ' ' + typed if typed else typed_cmd, bx1 - bx0 - 60 * u)
        bh = 200 * u + 44 * u * max(0, len(lines) - 1); by = ty + 60 * u
        d.rounded_rectangle([bx0, by, bx1, by + bh], 22 * u, fill=(255, 255, 255, 255), outline=(226, 221, 212, 255), width=max(1, int(2 * u)))
        att = e.o.get('attach', 'raw clips')
        if att:
            d.rounded_rectangle([bx0 + 22 * u, by + 20 * u, bx0 + 22 * u + font('uim', 22 * u).getlength(att) + 90 * u, by + 74 * u], 12 * u, fill=(244, 241, 235, 255))
            d.rounded_rectangle([bx0 + 34 * u, by + 34 * u, bx0 + 62 * u, by + 58 * u], 4 * u, outline=acc + (255,), width=max(2, int(3 * u)))
            d.text((bx0 + 76 * u, by + 47 * u), att, font=font('uim', 22 * u), fill=ink + (255,), anchor='lm')
        ty2 = by + 96 * u
        for j, ln in enumerate(lines):
            xx = bx0 + 26 * u
            if j == 0 and ln.startswith(cmd if typed else '/'):
                c_ = cmd if typed else typed_cmd
                d.rounded_rectangle([xx - 4 * u, ty2 - 4 * u, xx + fw_.getlength(c_) + 4 * u, ty2 + 40 * u], 6 * u, fill=(250, 229, 221, 255))
                d.text((xx, ty2), c_, font=fw_, fill=acc + (255,)); xx += fw_.getlength(c_ + ' '); ln = ln[len(c_):].lstrip()
            d.text((xx, ty2), ln, font=fw_, fill=ink + (255,))
            if j == len(lines) - 1 and int(lt * 4) % 2:
                cxp = xx + fw_.getlength(ln) + 3 * u; d.rectangle([cxp, ty2 + 2 * u, cxp + 3 * u, ty2 + 38 * u], fill=ink + (255,))
            ty2 += 44 * u
        d.ellipse([bx1 - 70 * u, by + bh - 66 * u, bx1 - 22 * u, by + bh - 18 * u], fill=acc + (255,))
        d.polygon([(bx1 - 46 * u, by + bh - 56 * u), (bx1 - 34 * u, by + bh - 40 * u), (bx1 - 58 * u, by + bh - 40 * u)], fill=(255, 255, 255, 255))
        if t_menu <= lt < t_prompt:
            mh = 92 * u * len(menu) + 60 * u; my = by - mh - 14 * u
            d.rounded_rectangle([bx0, my, bx1, my + mh], 18 * u, fill=(255, 255, 255, 255), outline=(226, 221, 212, 255), width=max(1, int(2 * u)))
            d.text((bx0 + 24 * u, my + 30 * u), 'Skills', font=font('uim', 20 * u), fill=grey + (255,), anchor='lm')
            for j, (nm, *ds) in enumerate(menu):
                yj = my + 60 * u + j * 92 * u
                if j == 0: d.rounded_rectangle([bx0 + 10 * u, yj, bx1 - 10 * u, yj + 86 * u], 12 * u, fill=(244, 232, 224, 255))
                d.text((bx0 + 70 * u, yj + 28 * u), nm, font=font('uib', 28 * u), fill=ink + (255 if j == 0 else 150,), anchor='lm')
                if ds: d.text((bx0 + 70 * u, yj + 62 * u), ds[0], font=font('uim', 19 * u), fill=grey + (255 if j == 0 else 150,), anchor='lm')
                d.text((bx0 + 34 * u, yj + 42 * u), '/', font=font('uim', 34 * u), fill=grey + (255,), anchor='mm')
    else:
        q = ease_out((lt - t_send) / 0.3)
        lines = wrap(cmd + ' ' + prompt, (bx1 - bx0) * 0.86)
        bh = 44 * u * len(lines) + 50 * u; by = H * 0.30 - q * H * 0.18
        d.rounded_rectangle([bx0 + (bx1 - bx0) * 0.08, by, bx1, by + bh], 20 * u, fill=(239, 235, 226, 255))
        ty2 = by + 24 * u
        for j, ln in enumerate(lines):
            xx = bx0 + (bx1 - bx0) * 0.08 + 26 * u
            if j == 0: d.text((xx, ty2), cmd, font=fw_, fill=acc + (255,)); xx += fw_.getlength(cmd + ' '); ln = ln[len(cmd):].lstrip()
            d.text((xx, ty2), ln, font=fw_, fill=ink + (255,)); ty2 += 44 * u
        sts = [s for s in str(e.o.get('status', 'Using skill effects|Editing your reel')).split('|') if s]
        sy = by + bh + 50 * u
        im.alpha_composite(_spark(40 * u), (int(bx0), int(sy - 4 * u)))
        for j, s in enumerate(sts):
            sk = clamp((lt - t_send - 0.25 - j * 0.4) / 0.2)
            if sk <= 0: continue
            yj = sy + j * 50 * u
            done = lt > t_send + 0.25 + (j + 1) * 0.4 + 0.3
            r0 = 13 * u; cx0 = bx0 + 76 * u; cy0 = yj + 16 * u
            if done:
                d.ellipse([cx0 - r0, cy0 - r0, cx0 + r0, cy0 + r0], fill=(80, 160, 90, int(255 * sk)))
                tick(d, cx0 - r0 * 0.55, cy0 - r0 * 0.5, r0 * 1.1, (255, 255, 255, int(255 * sk)), max(2, int(3 * u)))
            else:
                a0 = (lt * 540) % 360; d.arc([cx0 - r0, cy0 - r0, cx0 + r0, cy0 + r0], a0, a0 + 270, fill=grey + (int(255 * sk),), width=max(2, int(3 * u)))
            d.text((cx0 + 28 * u, cy0), s, font=font('uim', 28 * u), fill=ink + (int(255 * sk),), anchor='lm')
        d.rounded_rectangle([bx0, H * 0.86, bx1, H * 0.86 + 110 * u], 22 * u, fill=(255, 255, 255, 255), outline=(226, 221, 212, 255), width=max(1, int(2 * u)))
        d.text((bx0 + 26 * u, H * 0.86 + 40 * u), 'Reply...', font=font('uim', 28 * u), fill=grey + (255,), anchor='lm')
    return im


@effect('chat-prompt', 'a chat window born between your hands flies to full screen, a slash menu opens and your real prompt types')
def fx_chat_prompt(c, e):
    """text = the speaker's real prompt, cmd = the slash command (default /effects), menu = 'cmd::desc|...', status = 'a|b',
    fly_at = video second it fills the screen (default 0.45 s in), attach = folder chip, title, crumb."""
    u = c.W / 1080.0
    fly = float(e.o['fly_at']) - e.start if 'fly_at' in e.o else 0.45
    lt_full = max(0.0, c.lt - fly - 0.15)
    scr = chat_screen(c, e, lt_full)
    out = fade(c, e, 0.15)
    if c.lt < fly + 0.15:
        q = ease_inout(clamp((c.lt - fly) / 0.15)) if c.lt >= fly else 0.0
        s0 = 0.17; s = s0 + (1 - s0) * q
        hx, hy = c.fx, min(c.H * 0.8, c.fy + c.fw * 1.9)
        cx = hx + (c.W / 2 - hx) * q; cy = hy + (c.H / 2 - hy) * q
        pk = ease_back(clamp(c.lt / 0.18)); wob = (1 - q) * 4 * math.sin(c.lt * 7)
        sm = scr.resize((max(2, int(c.W * s)), max(2, int(c.H * s))), Image.BILINEAR)
        mm = Image.new('L', sm.size, 0); ImageDraw.Draw(mm).rounded_rectangle([0, 0, sm.width - 1, sm.height - 1], int(30 * u * (1 - q) + 2), fill=255); sm.putalpha(mm)
        place(c, shadowed(sm, 14, 8, 120) if q < 0.9 else sm, cx, cy, pk if q == 0 else 1.0, wob, out)
    else:
        comp(c, scr, 0, 0, out)
        c.m = c.m * 0


@effect('poll', 'an Instagram-style poll sticker pops, a touch dot taps your pick (text="Question?|Option A|Option B")')
def fx_poll(c, e):
    u = c.W / 1080.0; parts = str(e.o.get('text', 'Which one did best?|Option A|Option B')).split('|')
    q, opts = parts[0], parts[1:] or ['A', 'B']
    pick = int(e.o.get('pick', 1)) - 1; tap = _vsec(e, 'at', 1, [e.d * 0.5])[0]
    pct = [p for p in str(e.o.get('pct', '')).split('|') if p.strip()]
    w = int(c.W * 0.82); oh = 74 * u; h = int(110 * u + len(opts) * (oh + 16 * u) + 10 * u)
    voted = c.lt >= tap
    im = rrect(w, h, 34 * u, (250, 250, 250, 238)); d = ImageDraw.Draw(im)
    d.text((w / 2, 58 * u), q, font=font('uib', 40 * u), fill=FAB_INK + (255,), anchor='mm')
    for j, o in enumerate(opts):
        y = 104 * u + j * (oh + 16 * u)
        d.rounded_rectangle([28 * u, y, w - 28 * u, y + oh], oh / 2.6, fill=(232, 232, 236, 255))
        if voted:
            fk = ease_out((c.lt - tap) / 0.35); frac = (float(pct[j]) / 100 if j < len(pct) else (1.0 if j == pick else 0.0)) * fk
            if frac > 0: d.rounded_rectangle([28 * u, y, 28 * u + (w - 56 * u) * frac, y + oh], oh / 2.6, fill=((196, 205, 228, 255) if j == pick else (214, 214, 220, 255)))
            if j < len(pct): d.text((w - 54 * u, y + oh / 2), pct[j] + '%', font=font('uib', 28 * u), fill=FAB_INK + (255,), anchor='rm')
        d.text((w / 2, y + oh / 2), o, font=font('uib', 30 * u), fill=FAB_INK + (255,), anchor='mm')
    k = ease_back(c.lt / 0.32) if c.lt < 0.32 else 1.0
    cx, cy = c.W / 2, c.H * float(e.o.get('y', 0.08)) + h / 2
    place(c, shadowed(im, 18, 8, 110), cx, cy, 0.7 + 0.3 * k, 0, fade(c, e) * clamp(c.lt / 0.1))
    ty = cy - h / 2 + 104 * u + pick * (oh + 16 * u) + oh / 2; tx = cx + w * 0.3
    t0 = tap - 0.45
    if t0 < c.lt < tap + 0.35:
        mk = ease_inout(clamp((c.lt - t0) / 0.42)); px = tx + (1 - mk) * w * 0.15; py = ty + (1 - mk) * h * 0.9
        r = 26 * u * (0.82 if abs(c.lt - tap) < 0.08 else 1.0)
        dot = Image.new('RGBA', (int(2 * r + 8), int(2 * r + 8)), (0, 0, 0, 0))
        ImageDraw.Draw(dot).ellipse([4, 4, 2 * r + 4, 2 * r + 4], fill=(150, 150, 156, 170), outline=(255, 255, 255, 200), width=max(2, int(3 * u)))
        place(c, dot, px, py, 1.0, 0, fade(c, e) * clamp((tap + 0.35 - c.lt) / 0.15))


# ---------- carousel-phone ----------
def _phone(w, screen):
    """An iPhone-like frame around a screen image."""
    h = int(w * 2.05); b = int(w * 0.035)
    im = rrect(w, h, w * 0.14, (18, 18, 20, 255)); s = screen.resize((w - 2 * b, h - 2 * b), Image.BILINEAR).convert('RGBA')
    m = Image.new('L', s.size, 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, s.width - 1, s.height - 1], int(w * 0.11), fill=255); s.putalpha(m)
    im.alpha_composite(s, (b, b)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([w * 0.36, b + w * 0.025, w * 0.64, b + w * 0.085], w * 0.03, fill=(8, 8, 10, 255))
    return im


@effect('carousel-phone', 'a tilted phone slides up with your carousel swiping slide to slide; the label column flips to the right')
def fx_carousel_phone(c, e):
    """images = folder of the real carousel slides (else frames of the video), handle, every (s per slide),
    text = right column lines ('^SMALL CAPS' lines allowed), label, at = video seconds per line."""
    u = c.W / 1080.0; sl = e.cards or []; every = float(e.o.get('every', 0.55)); handle = e.o.get('handle', '@your.handle')
    pw = int(c.W * 0.5); sw_, sh_ = 500, 1025
    idx = c.lt / every; i0 = int(idx); fr = clamp((idx - i0 - 0.7) / 0.3)
    def slide(j):
        if not sl: return Image.new('RGB', (500, 500), (60, 60, 60))
        im = sl[j % len(sl)].convert('RGB'); s = max(500 / im.width, 500 / im.height)
        im = im.resize((int(im.width * s) + 1, int(im.height * s) + 1), Image.LANCZOS); l, t = (im.width - 500) // 2, (im.height - 500) // 2
        return im.crop((l, t, l + 500, t + 500))
    scr = Image.new('RGBA', (sw_, sh_), (255, 255, 255, 255)); d = ImageDraw.Draw(scr)
    d.text((26, 74), 'Feed', font=font('uib', 30), fill=FAB_INK + (255,), anchor='lm')
    d.ellipse([20, 118, 60, 158], fill=(214, 41, 118, 255)); d.text((72, 138), handle.lstrip('@'), font=font('uib', 20), fill=FAB_INK + (255,), anchor='lm')
    a, b = cached(e, ('sl', i0), lambda: slide(i0)), cached(e, ('sl', i0 + 1), lambda: slide(i0 + 1))
    off = int(500 * ease_inout(fr))
    scr.paste(a, (-off, 175)); scr.paste(b, (500 - off, 175))
    n = max(2, min(8, len(sl) or 4))
    for j in range(n):
        d.ellipse([250 - n * 9 + j * 18, 690, 258 - n * 9 + j * 18, 698], fill=((0, 149, 246, 255) if j == (i0 + (fr > 0.5)) % n else (200, 200, 205, 255)))
    hh = heart(34, (30, 30, 32)); scr.alpha_composite(hh, (24, 712))
    d.ellipse([74, 714, 104, 744], outline=FAB_INK + (255,), width=3); d.polygon([(130, 716), (162, 728), (130, 742)], outline=FAB_INK + (255,))
    d.text((26, 780), handle.lstrip('@') + '  ' + e.o.get('caption', ''), font=font('uim', 20), fill=FAB_INK + (255,))
    if 'side' not in e.state:
        left = c.fx >= c.W / 2
        room = (c.fx - c.fw * 0.75) if left else (c.W - c.fx - c.fw * 0.75)
        e.state['side'] = (left, clamp(room / (c.W * 0.5), 0.62, 1.0))
    left, sc = e.state['side']
    ph = cached(e, ('ph', i0, round(fr, 2)), lambda: _phone(pw, scr))
    k = ease_out(c.lt / 0.35); out = fade(c, e)
    hw = pw * sc / 2
    bx = (c.W * 0.03 + hw) if left else (c.W * 0.97 - hw)
    cx = bx + (-1 if left else 1) * (1 - k) * c.W * 0.2; cy = c.H * 0.47 + (1 - k) * c.H * 0.55
    _scrim(c, e, c.H * 0.22, clamp(c.lt / 0.25) * out)
    place(c, shadowed(ph, 20, 10, 120), cx, cy, sc, (6 if left else -6) * k + (12 if left else -12) * (1 - k), out)
    lines = [l for l in str(e.o.get('text', '^AND CREATE|carousels|^AUTOMATICALLY|^POSTED')).split('|') if l.strip()]
    lab = None
    if not lines[0].startswith('^') and e.o.get('label'): lab = e.o['label']
    times = _vsec(e, 'at', len(lines), [0.2 + 0.3 * i for i in range(len(lines))])
    fab_block(c, e, lines, times, c.W * 0.93 if left else c.W * 0.07, c.H * 0.05, 0.78, align='right' if left else 'left', behind=False, label=lab)


@effect('views-jump', 'this reel with its views -> an arrow draws -> that reel, the big number blurs in (REAL numbers only)')
def fx_views_jump(c, e):
    """from / to = the real view counts, images = folder with the two real covers (else frames of the video),
    labels = 'THIS|THAT', at = video seconds of 'this' and 'that'."""
    u = c.W / 1080.0; t1, t2 = _vsec(e, 'at', 2, [0.1, e.d * 0.5])
    a, b = str(e.o.get('from', '1,000')), str(e.o.get('to', '10K')); la, lb = (str(e.o.get('labels', 'THIS|THAT')).split('|') + ['', ''])[:2]
    cw = int(c.W * 0.27); out = fade(c, e)
    cards = e.cards or [Image.new('RGB', (9, 16), (90, 90, 90))]
    def mkcard(j, n):
        im = card(cards[j % len(cards)], cw, 0.06); d = ImageDraw.Draw(im)
        d.text((im.width * 0.16, im.height * 0.84), '▷ ' + n, font=font('uib', 24 * u), fill=(255, 255, 255, 255), anchor='lm')
        return im
    A = cached(e, 'A', lambda: mkcard(0, a)); B = cached(e, 'B', lambda: mkcard(1, b))
    yA = c.H * 0.2
    _scrim(c, e, c.H * 0.36, clamp((c.lt - t1) / 0.25) * out)
    k1 = ease_out((c.lt - t1) / 0.3)
    if k1 > 0:
        place(c, A, c.W * 0.21, yA + (1 - k1) * 40 * u, 1.0, 0, out * clamp(k1 * 2))
        comp(c, fab_label(la, 26 * u), c.W * 0.07, c.H * 0.04, out * k1)
        na = cached(e, 'na', lambda: text_img(a, 64 * u, 'fab', FAB_WHITE, shadow=3)); comp(c, na, c.W * 0.37, yA - 120 * u, out * k1)
        comp(c, cached(e, 'vw', lambda: fab_label('VIEWS', 22 * u, 0.8)), c.W * 0.385, yA - 50 * u, out * k1)
    if c.lt > t2 - 0.35:
        ak = ease_inout((c.lt - t2 + 0.35) / 0.35)
        lay = Image.new('RGBA', (c.W, c.H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
        x0, x1, y = c.W * 0.40, c.W * 0.62, yA + 40 * u
        pts = [(x0 + (x1 - x0) * s, y - math.sin(math.pi * s) * 30 * u) for s in np.linspace(0, ak, 24)]
        if len(pts) > 1: d.line(pts, fill=(235, 238, 245, 230), width=max(2, int(4 * u)), joint='curve')
        if ak > 0.98:
            d.line([(x1 - 22 * u, y - 14 * u), (x1, y), (x1 - 24 * u, y + 12 * u)], fill=(235, 238, 245, 230), width=max(2, int(4 * u)), joint='curve')
        comp(c, lay, 0, 0, out)
    k2 = ease_out((c.lt - t2) / 0.3)
    if k2 > 0:
        place(c, B, c.W * 0.79, yA + (1 - k2) * 40 * u, 1.0, 0, out * clamp(k2 * 2))
        li = fab_label(lb, 26 * u); comp(c, li, c.W * 0.93 - li.width, c.H * 0.04, out * k2)
        nb = cached(e, 'nb', lambda: text_img(b, 130 * u, 'fab', _acc(), shadow=6))
        comp(c, _blur(nb, (1 - k2) * 18 * u), c.W * 0.95 - nb.width, yA + B.height * 0.42, out * k2)


@effect('studio-panel', 'your shot drops into a dark app window: a checklist ticks one by one while a playhead runs the timeline')
def fx_studio_panel(c, e):
    """text = checklist items with '|', ticks = video seconds per item (else spread over the effect), title."""
    u = c.W / 1080.0 * 1.3; items = [s for s in str(e.o.get('text', 'Cut the dead air|Captions|Effects|Colour grade')).split('|') if s]
    tk = _vsec(e, 'ticks', len(items), [0.4 + (e.d - 0.9) * i / max(1, len(items) - 1) for i in range(len(items))])
    k = ease_out(c.lt / 0.3); out = fade(c, e)
    bg = np.zeros_like(c.img) + np.float32([0.07, 0.07, 0.08])
    tw, th = int(c.W * (1 - 0.22 * k)), int(c.H * (1 - 0.30 * k))
    x0, y0 = int(c.W * 0.11 * k * 1.6) if k > 0 else 0, int(c.H * 0.075 * k)
    x0 = int((c.W - tw) / 2 + c.W * 0.06 * k)
    inset = cv2.resize(c.img, (tw, th), interpolation=cv2.INTER_AREA)
    m = to_np(rrect(tw, th, 22 * u * k + 1, (255, 255, 255, 255)))[..., 3:4]
    o = bg.copy(); reg = o[y0:y0 + th, x0:x0 + tw]; reg[:] = reg * (1 - m) + inset * m
    c.img = (c.img * (1 - k) + o * k).astype(np.float32)
    mm = np.zeros_like(c.m); mm[y0:y0 + th, x0:x0 + tw] = cv2.resize(c.m, (tw, th)) * m[..., 0]; c.m = c.m * (1 - k) + mm * k
    s = tw / c.W; c.fx, c.fy, c.fw = x0 + c.fx * s, y0 + c.fy * s, c.fw * s
    if k < 0.3: return
    lay = Image.new('RGBA', (c.W, c.H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.text((c.W / 2, 36 * u), e.o.get('title', 'Studio'), font=font('uib', 28 * u), fill=(235, 235, 240, 255), anchor='mm')
    for j in range(3): d.ellipse([24 * u + j * 22 * u, 28 * u, 38 * u + j * 22 * u, 42 * u], fill=(90, 90, 96, 255))
    pw, ph_ = c.W * 0.46, 70 * u + 60 * u * len(items)
    px, py = c.W * 0.045, c.H * 0.14
    d.rounded_rectangle([px, py, px + pw, py + ph_], 18 * u, fill=(22, 22, 26, 225), outline=(60, 60, 68, 255), width=max(1, int(2 * u)))
    done_n = sum(1 for t in tk if c.lt >= t)
    d.rounded_rectangle([px + 22 * u, py + 22 * u, px + 22 * u + (pw - 44 * u) * done_n / len(items), py + 28 * u], 3 * u, fill=(235, 235, 240, 255))
    for j, it in enumerate(items):
        y = py + 62 * u + j * 60 * u; on = c.lt >= tk[j]; r = 13 * u; cx = px + 40 * u
        if on:
            d.ellipse([cx - r, y - r + 12 * u, cx + r, y + r + 12 * u], fill=(225, 228, 238, 255))
            tick(d, cx - r * 0.55, y + 12 * u - r * 0.45, r * 1.1, (22, 22, 26, 255), max(2, int(3 * u)))
        elif j == done_n and c.lt > tk[j] - 0.6:
            a0 = (c.lt * 540) % 360; d.arc([cx - r, y - r + 12 * u, cx + r, y + r + 12 * u], a0, a0 + 270, fill=(200, 200, 210, 255), width=max(2, int(3 * u)))
        else:
            d.ellipse([cx - r, y - r + 12 * u, cx + r, y + r + 12 * u], outline=(90, 90, 98, 255), width=max(2, int(2 * u)))
        d.text((cx + 30 * u, y + 12 * u), it, font=font('uim', 27 * u), fill=((235, 235, 240, 255) if on else (130, 130, 138, 255)), anchor='lm')
    ty = c.H * 0.875; th2 = 70 * u
    d.rectangle([0, ty - 30 * u, c.W, c.H], fill=(14, 14, 16, 255))
    nb = 22; pg = clamp(c.lt / e.d)
    for j in range(nb):
        bx = 24 * u + j * (c.W - 48 * u) / nb; bw = (c.W - 48 * u) / nb - 6 * u
        filled = j / nb < pg
        d.rounded_rectangle([bx, ty, bx + bw, ty + th2], 5 * u, fill=((70, 74, 86, 255) if filled else (34, 34, 40, 255)))
    phx = 24 * u + (c.W - 48 * u) * pg
    d.line([(phx, ty - 22 * u), (phx, ty + th2 + 8 * u)], fill=(240, 240, 245, 255), width=max(2, int(3 * u)))
    d.ellipse([phx - 7 * u, ty - 30 * u, phx + 7 * u, ty - 16 * u], fill=(240, 240, 245, 255))
    comp(c, lay, 0, 0, out * clamp((k - 0.3) / 0.4))


@effect('follow-card', 'a profile card pops, Follow flips to Following, "follow me" rises from behind it, a tilted handle tag lands')
def fx_follow_card(c, e):
    """name, handle, at = video second of the tap, words = the two-tone words (default 'follow me'), label, tag=0 to hide the tag.
    scale = size multiplier (default 1; ~0.6 for 16:9, where the 9:16 sizes cover the face), y = card centre as a fraction of height."""
    u = c.W / 1080.0 * float(e.o.get('scale', 1)); at = _vsec(e, 'at', 1, [e.d * 0.35])[0]; out = fade(c, e)
    name, handle = e.o.get('name', 'Your Name'), e.o.get('handle', '@your.handle')
    on = c.lt >= at
    cw, ch = int(1080.0 * 0.82 * u), int(118 * u)
    im = rrect(cw, ch, 24 * u, (252, 252, 252, 245)); d = ImageDraw.Draw(im)
    fcp = face_chip(c, e, 78 * u); im.alpha_composite(fcp, (int(22 * u), int(20 * u)))
    d.text((120 * u, 46 * u), handle.lstrip('@'), font=font('uib', 30 * u), fill=FAB_INK + (255,), anchor='lm')
    d.text((120 * u, 82 * u), name, font=font('uim', 22 * u), fill=(130, 130, 136, 255), anchor='lm')
    bw = 190 * u; bx = cw - bw - 24 * u
    d.rounded_rectangle([bx, 34 * u, bx + bw, 84 * u], 12 * u, fill=((232, 232, 236, 255) if on else (0, 149, 246, 255)))
    d.text((bx + bw / 2, 59 * u), 'Following' if on else 'Follow', font=font('uib', 25 * u), fill=(FAB_INK if on else (255, 255, 255)) + (255,), anchor='mm')
    k = ease_back(c.lt / 0.3) if c.lt < 0.3 else 1.0
    cy = c.H * float(e.o['y']) if e.o.get('y') else min(c.H * 0.62, c.fy + c.fw * 1.45)
    if e.o.get('label'):
        comp(c, cached(e, 'lab', lambda: fab_label(e.o['label'], 27 * u)), c.W * 0.075, c.H * 0.06, out * clamp(c.lt / 0.2))
    wk = ease_out((c.lt - 0.12) / 0.45)
    if wk > 0:
        wi = cached(e, 'w', lambda: fab_line(_parse_line(e.o.get('words', '~follow~ me'), 0, 1, True), 120 * u))
        ytop = c.H * 0.09; ystart = cy - wi.height * 0.3
        _scrim(c, e, ytop + wi.height, out)
        hide = (ytop + wi.height * 0.8) < (c.fy - c.fw * 1.3)
        comp(c, _blur(wi, (1 - wk) * 10 * u), c.W * 0.06, ystart + (ytop - ystart) * wk, out * clamp(wk * 2), behind=hide)
    sq = 1 - 0.08 * math.sin(math.pi * clamp((c.lt - at) / 0.25)) if on else 1.0
    place(c, shadowed(im, 16, 8, 110), c.W / 2, cy, (0.7 + 0.3 * k) * sq, 0, out * clamp(c.lt / 0.1))
    if str(e.o.get('tag', '1')) not in ('0', 'no'):
        gk = ease_back((c.lt - 0.2) / 0.3)
        if gk > 0:
            tg = cached(e, 'tag', lambda: rrect(font('uib', 30 * u).getlength(handle) + 44 * u, 58 * u, 12 * u, (18, 18, 20, 240)))
            if 'tagd' not in e.state:
                tg = tg.copy(); ImageDraw.Draw(tg).text((tg.width / 2, tg.height / 2), handle, font=font('uib', 30 * u), fill=(250, 250, 250, 255), anchor='mm'); e.state['tagd'] = tg
            place(c, e.state['tagd'], c.fx + c.fw * 0.9, min(c.H * 0.92, c.fy + c.fw * 2.7), 0.6 + 0.4 * gk, 9, out)


def comment_light(c, e):
    """Comment: a light bar under the label types the word on its spoken onset, posts, then the reply drops in."""
    u = c.W / 1080.0; word = e.o.get('text', 'SYSTEM'); out = fade(c, e)
    handle = e.o.get('handle', 'your.handle'); reply = e.o.get('reply', 'Sent you the link')
    t_type = _vsec(e, 'at', 1, [0.45])[0]
    t_post = t_type + 0.07 * len(word) + 0.35; t_rep = t_post + float(e.o.get('reply_gap', 0.5))
    _scrim(c, e, c.H * 0.14, clamp(c.lt / 0.25) * out)
    if e.o.get('label'):
        comp(c, cached(e, 'lab', lambda: fab_label(e.o['label'], 27 * u)), c.W * 0.075, c.H * 0.06, out * clamp(c.lt / 0.2))
    bw, bh = int(c.W * 0.86), int(88 * u); y = c.H * 0.06 + 52 * u
    k = ease_out(c.lt / 0.3)
    if c.lt < t_post:
        typed = word[:int(clamp((c.lt - t_type) / (0.07 * len(word))) * len(word) + 1e-3)] if c.lt >= t_type else ''
        im = rrect(bw, bh, 20 * u, (250, 250, 250, 240)); d = ImageDraw.Draw(im)
        d.ellipse([18 * u, 18 * u, 70 * u, 70 * u], fill=(205, 205, 210, 255))
        if typed:
            d.text((92 * u, bh / 2), typed, font=font('uim', 36 * u), fill=FAB_INK + (255,), anchor='lm')
            if int(c.lt * 4) % 2: cx_ = 92 * u + font('uim', 36 * u).getlength(typed) + 3 * u; d.rectangle([cx_, 24 * u, cx_ + 3 * u, bh - 24 * u], fill=FAB_INK + (255,))
            d.text((bw - 28 * u, bh / 2), 'Post', font=font('uib', 30 * u), fill=(0, 149, 246, 255), anchor='rm')
        else:
            d.text((92 * u, bh / 2), 'Add a comment...', font=font('uim', 34 * u), fill=(140, 140, 146, 255), anchor='lm')
        comp(c, shadowed(im, 12, 5, 90), c.W * 0.07 - 26, y - 26 + (1 - k) * 20 * u, out * k)
    else:
        rh = 160 * u if c.lt < t_rep else 300 * u
        im = rrect(bw, int(rh), 20 * u, (250, 250, 250, 240)); d = ImageDraw.Draw(im)
        d.ellipse([18 * u, 20 * u, 70 * u, 72 * u], fill=(205, 205, 210, 255))
        d.text((92 * u, 34 * u), 'you', font=font('uib', 24 * u), fill=FAB_INK + (255,), anchor='lm')
        d.text((92 * u + font('uib', 24 * u).getlength('you '), 34 * u), ' now', font=font('uim', 22 * u), fill=(140, 140, 146, 255), anchor='lm')
        d.text((92 * u, 76 * u), word, font=font('uim', 38 * u), fill=FAB_INK + (255,), anchor='lm')
        d.text((92 * u, 120 * u), 'Reply', font=font('uim', 21 * u), fill=(140, 140, 146, 255), anchor='lm')
        hh = heart(26 * u, (150, 150, 156)); im.alpha_composite(hh, (int(bw - 50 * u), int(60 * u)))
        if c.lt >= t_rep:
            rk = ease_out((c.lt - t_rep) / 0.25); a8 = int(255 * rk); ry = 150 * u + (1 - rk) * 14 * u
            fc = _alpha(face_chip(c, e, 44 * u), rk); im.alpha_composite(fc, (int(104 * u), int(ry)))
            d.text((160 * u, ry + 16 * u), handle.lstrip('@'), font=font('uib', 23 * u), fill=FAB_INK + (a8,), anchor='lm')
            d.text((160 * u + font('uib', 23 * u).getlength(handle.lstrip('@') + ' '), ry + 16 * u), ' now', font=font('uim', 21 * u), fill=(140, 140, 146, a8), anchor='lm')
            fr_ = font('uim', 32 * u); words = reply.split(); ln, cur = [], ''
            for w in words:
                tt = (cur + ' ' + w).strip()
                if fr_.getlength(tt) > bw - 220 * u and cur: ln.append(cur); cur = w
                else: cur = tt
            ln.append(cur)
            for j, l in enumerate(ln[:2]): d.text((160 * u, ry + 54 * u + j * 38 * u), l, font=fr_, fill=FAB_INK + (a8,), anchor='lm')
        comp(c, shadowed(im, 12, 5, 90), c.W * 0.07 - 26, y - 26, out)


_comment_box_orig = EFFECTS['comment-box'][0]
@effect('comment-box', 'an Instagram comments sheet above your head types your word, posts it, gets a heart and your reply (look=light: light bar)')
def fx_comment_box2(c, e):
    (comment_light if e.o.get('look') == 'light' else _comment_box_orig)(c, e)


# sound cues (whoosh on walls/transitions, click on taps, pop on cards)
def _cues_simple(kind, g, at_key=None, lead=0.0):
    def fn(f):
        ts = [float(x) for x in str(f.o.get(at_key, '')).split('|') if x.strip()] if at_key else []
        return [{'t': round(t, 3), 'type': kind, 'g': g} for t in (ts or [f.start + lead])]
    return fn
if 'SFX_CUES_FN' in globals():
    SFX_CUES_FN.update({'name-wall': _cues_simple('whoosh', 0.35), 'whip-flare': _cues_simple('whoosh', 0.5, lead=0.1),
                        'poll': _cues_simple('click', 0.5, 'at'), 'follow-card': _cues_simple('click', 0.55, 'at'),
                        'stand-out': _cues_simple('whoosh', 0.3), 'chat-prompt': _cues_simple('whoosh', 0.35, 'fly_at'),
                        'views-jump': _cues_simple('pop', 0.45, 'at'), 'carousel-phone': _cues_simple('whoosh', 0.3)})


# Tag all SahavEffects (ours) in fx.py --list, including the Launch pack, without editing fx_builds.py.
SAHAV_FX = {'pop-sticker': '52 Pop Sticker', 'post-card': '53 Post Card', 'ui-mock': '54 UI Mock', 'mascot': '55 Bachi avatar',
            'key-words': '56 Key Words', 'name-wall': '57 Name Wall', 'word-texture': '58 Word Texture', 'melt': '59 Melt',
            'stand-out': '60 Stand Out', 'whip-flare': '61 Whip Flare', 'chat-prompt': '62 Chat Prompt', 'poll': '63 Poll Sticker',
            'carousel-phone': '64 Carousel Phone', 'views-jump': '65 Views Jump', 'studio-panel': '66 Studio Panel',
            'follow-card': '67 Follow Card'}
for _k, _n in SAHAV_FX.items():
    if _k in EFFECTS and not EFFECTS[_k][1].startswith('[SahavEffects'):
        EFFECTS[_k] = (EFFECTS[_k][0], f'[SahavEffects {_n}] ' + EFFECTS[_k][1])
