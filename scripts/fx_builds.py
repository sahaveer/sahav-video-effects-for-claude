# ---------- Launch pack (SahavEffects 52-55) ----------
# Loaded into fx.py's globals (like fx_private.py).
#   pop-sticker : full frame, a puff of smoke pops a tilted sticker beside the chin (instead of captions)
#   post-card   : Split (speaker in a rounded card, head breaking out of its top) + a post that types in
#   ui-mock     : Split + an app screen that acts out the spoken words (click, fly, fill)
#   mascot      : an avatar (default "Bachi", our pixel buddy) that walks, hops, waves, holds a flag
# Rule: words on a post card are a real post or the user's own words. Never invent quotes or numbers.
import re as _re

BCREAM, BTERRA, BINK, BGREY, BLINE = (243, 239, 234), (217, 101, 75), (28, 28, 30), (128, 124, 118), (226, 221, 214)
FONT['didoneib'] = FONT['didonei']; WGHT['didoneib'] = (780,)
ALIASES.update({'sticker': 'pop-sticker', 'stickers': 'pop-sticker', 'puff-sticker': 'pop-sticker',
                'post': 'post-card', 'x-post': 'post-card', 'tweet': 'post-card',
                'app-mock': 'ui-mock', 'ui': 'ui-mock', 'mockup': 'ui-mock', 'mari': 'mascot', 'bachi': 'mascot', 'buddy': 'mascot', 'avatar': 'mascot'})


# ---------- shared: cream canvas + speaker card ----------
_bbg, _sdf = {}, {}
def builds_bg(W, H):
    if (W, H) not in _bbg:
        im = np.ones((H, W, 3), np.float32) * (np.float32(BCREAM) / 255)
        lay = np.zeros((H, W), np.float32)
        for (x, y, w, h, v) in ((0.0, -0.06, 0.48, 0.2, 0.045), (0.55, -0.04, 0.5, 0.17, 0.045), (0.18, 0.1, 0.7, 0.05, -0.04),
                                (0.62, 0.16, 0.5, 0.04, -0.03), (0.0, 0.35, 1.0, 0.5, 0.012)):
            cv2.rectangle(lay, (int(x * W), int(y * H)), (int((x + w) * W), int((y + h) * H)), v, -1)
        lay = cv2.GaussianBlur(lay, (0, 0), W * 0.05)
        _bbg[(W, H)] = np.clip(im + lay[..., None], 0, 1).astype(np.float32)
    return _bbg[(W, H)]


def rect_sdf(W, H, x0, y0, x1, y1, r):
    """Signed distance to a rounded rectangle (negative inside), cached."""
    k = (W, H, int(x0), int(y0), int(x1), int(y1), int(r))
    if k not in _sdf:
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        qx = np.abs(xx - (x0 + x1) / 2) - ((x1 - x0) / 2 - r); qy = np.abs(yy - (y0 + y1) / 2) - ((y1 - y0) / 2 - r)
        out = np.sqrt(np.maximum(qx, 0) ** 2 + np.maximum(qy, 0) ** 2) + np.minimum(np.maximum(qx, qy), 0) - r
        if len(_sdf) > 6: _sdf.clear()
        _sdf[k] = out
    return _sdf[k]


def builds_split(c, e, card_top=None):
    """Speaker isolated in a rounded terracotta-outlined card at the bottom of a cream canvas, the card running off the
    bottom edge and the head breaking out of its top (person mask). Sets c.plate = (x0, y0, x1, y1) for the top plate,
    c.card_top, and moves c.fx/c.fy/c.fw to the new face. Face is centred."""
    W, H = c.W, c.H; card_top = float(e.o.get('card_top', card_top or 0.765))
    s = clamp(float(e.o.get('face', 0.30)) * W / max(c.fw, 1.0), 0.55, 2.4)
    tx, ty = W / 2 - c.fx * s, H * (card_top + float(e.o.get('face_y', 0.065))) - c.fy * s
    M = np.float32([[s, 0, tx], [0, s, ty]])
    warped = cv2.warpAffine(c.img, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    wm = cv2.warpAffine(c.m, M, (W, H), flags=cv2.INTER_LINEAR)
    x0, x1, y0, y1, r = W * 0.06, W * 0.94, H * card_top, H * 1.04, W * 0.045
    d = rect_sdf(W, H, x0, y0, x1, y1, r)
    m = np.clip(0.5 - d, 0, 1)
    out = builds_bg(W, H) * (1 - m[..., None]) + warped * m[..., None]
    glow = (np.exp(-np.maximum(d, 0) / (W * 0.012)) * (d > 0) * 0.28)[..., None]
    bw = max(2.0, W / 320)
    ring = np.clip(bw / 2 + 0.5 - np.abs(d + bw / 2), 0, 1)[..., None]
    T = np.float32(BTERRA) / 255
    out = out * (1 - glow) + T * glow
    out = out * (1 - ring) + T * ring
    if e.o.get('pop_out', '1') not in ('0', 'false', 'no'):
        rows = np.arange(H, dtype=np.float32)[:, None]
        # the head sits in front of the card's outline + glow (no red line across the face)
        edge = np.clip((1 - m) + ring[..., 0] + glow[..., 0] * 4, 0, 1)
        pm = wm * edge * np.clip((y0 + r + bw * 2 - rows) / 3.0, 0, 1)
        out = out * (1 - pm[..., None]) + warped * pm[..., None]
        wm = np.maximum(wm * m, pm)
    else: wm = wm * m
    c.img, c.m = out.astype(np.float32), wm.astype(np.float32)
    c.fx, c.fy, c.fw = c.fx * s + tx, c.fy * s + ty, c.fw * s
    c.card_top = y0; c.plate = (W * 0.06, H * 0.12, W * 0.94, H * 0.535)
    add_target(c, 'face', (c.fx - c.fw / 2, c.fy - c.fw * 0.6, c.fw, c.fw * 1.2))


def spaced(s, size, kind, fill, track=0.12):
    f = font(kind, size); w = sum(f.getlength(ch) for ch in s) + track * size * (len(s) - 1)
    bb = f.getbbox('HAgy'); im = Image.new('RGBA', (int(w) + 4, int(bb[3] - bb[1] + size * 0.3)), (0, 0, 0, 0)); d = ImageDraw.Draw(im); x = 2
    for ch in s: d.text((x, -bb[1] + size * 0.12), ch, font=f, fill=tuple(fill) + (255,)); x += f.getlength(ch) + track * size
    return im


def star4(size, color=(255, 196, 61)):
    s = int(size); im = Image.new('RGBA', (s, s), (0, 0, 0, 0)); h = s / 2; n = s * 0.13
    ImageDraw.Draw(im).polygon([(h, 0), (h + n, h - n), (s, h), (h + n, h + n), (h, s), (h - n, h + n), (0, h), (h - n, h - n)], fill=tuple(color) + (255,))
    return im


def fmt_count(target, p):
    m = _re.match(r'\s*([\d,.]+)\s*([KkMm]?)', str(target))
    if not m: return str(target)
    v = float(m.group(1).replace(',', '')) * p; suf = m.group(2)
    if suf: return (f'{v:.1f}'.rstrip('0').rstrip('.') if v < 100 else f'{v:.0f}') + suf.upper()
    return f'{int(round(v)):,}'


# ---------- avatars: pixel characters drawn in code (one letter per pixel, scaled up nearest-neighbour so they stay
# crisp). Each avatar = base grid + colours + a pose function + anchors (in grid cells) for the hand that holds the
# flag and the hand that holds the pointer. Pick one with avatar=<name> on mascot / pop-sticker / post-card / ui-mock.
# To add another one (e.g. a generic AI bot) register it in AVATARS with the same keys. Our own characters only:
# never draw another brand's mascot or logo.
#
# "bachi": the bachi-cap body (teal, dark
# nose, cream mouth bar), with a swept-up dark quiff with grey streaks in place of the cap, thick black specs with
# round white eyes and black pupils (so a blink reads), and longer arms hanging down the sides with tan hands.
# 'happy' = ^ ^ eyes + a U-shaped smile (mouth corners lift). Legs (both avatars): thigh, knee, shin, shoe, so the speaker
# can walk with a knee lift and sit on an edge (a card, a sticker, the user's shoulder) with the speaker's legs hanging.
_BACHI = ['..........RRRR........', '.......RRRRYRRRR......', '.....RRRYRRRRYRRRR....', '....RRRRRRYRRRRRRRR...',
          '....RRBBBBBBBBBBRRR...', '....RBBBBBBBBBBBBR....', '....DKKKKKKKKKKKKD....', '....DKWEWKBBKWEWKD....',
          '....DKWEWKBBKWEWKD....', '....DBKKKBBBBKKKBD....', '..BBDBBBBBMMBBBBBDBB..', '..BBDBBCCCCCCCCBBDBB..',
          '..BBDBBCCCCCCCCBBDBB..', '..HHDBBBBBBBBBBBBDHH..', '..HHDDDDDDDDDDDDDDHH..'] + ['.' * 22] * 4
_BACHI_COL = {'D': (18, 52, 62), 'B': (36, 124, 136), 'C': (240, 232, 212), 'K': (16, 16, 20), 'W': (252, 252, 250),
              'E': (12, 12, 14), 'M': (18, 52, 62), 'R': (30, 28, 32), 'Y': (132, 130, 134), 'H': (226, 160, 104),
              'J': (52, 96, 108), 'F': (24, 24, 30)}


def _legs(N, w, L, R):
    """Four rows of legs (thigh, knee, shin, foot) under the body, for a grid w wide whose left leg starts at column L
    and right leg at column R (each leg 2 wide; J = knee highlight, F = shoe). N = set of pose parts."""
    def row(*segs):
        r = ['.'] * w
        for x, t in segs:
            for i, ch in enumerate(t): r[x + i] = ch
        return ''.join(r)
    if 'sit' in N or 'sit2' in N:  # seated on an edge: knees towards us, shins hanging, feet turned out
        rows = [row((L - 1, 'JJJ'), (R, 'JJJ')), row((L - 1, 'DD'), (R + 1, 'DD')), row((L - 1, 'DD'), (R + 1, 'DD')),
                row((L - 2, 'FFF'), (R + 1, 'FFF'))]
        if 'sit2' in N:  # swinging the left foot out
            rows[1] = row((L - 2, 'DD'), (R + 1, 'DD')); rows[2] = row((L - 3, 'FFF'), (R + 1, 'DD')); rows[3] = row((R + 1, 'FFF'))
        return rows
    if 'walk1' in N:  # left knee up
        return [row((L, 'DD'), (R, 'DD')), row((L, 'JJ'), (R, 'JJ')), row((L - 1, 'FFF'), (R, 'DD')), row((R, 'FFF'))]
    if 'walk2' in N:  # right knee up
        return [row((L, 'DD'), (R, 'DD')), row((L, 'JJ'), (R, 'JJ')), row((L, 'DD'), (R, 'FFF')), row((L - 1, 'FFF'))]
    if 'hop' in N:    # legs tucked
        return [row((L, 'DD'), (R, 'DD')), row((L, 'JJ'), (R, 'JJ')), row((L - 1, 'FFF'), (R, 'FFF')), row()]
    return [row((L, 'DD'), (R, 'DD')), row((L, 'JJ'), (R, 'JJ')), row((L, 'DD'), (R, 'DD')), row((L - 1, 'FFF'), (R, 'FFF'))]


def _bachi_pose(name):
    N = set(name.split('+')); g = [list(r) for r in _BACHI]
    def put(y, x, ch): g[y][x] = ch
    def eye(x0, top, bot):  # x0 = first interior column of a lens (lens interior is 3 wide, rows 7-8)
        for i in range(3): put(7, x0 + i, top[i]); put(8, x0 + i, bot[i])
    if N & {'blink', 'wink'}:  # lids down: teal skin with a dark lash line
        for x0 in ((6, 13) if 'blink' in N else (13,)): eye(x0, 'BBB', 'EEE')
    if 'happy' in N:  # ^ ^ eyes and a smile
        for x0 in (6, 13): eye(x0, 'EWE', 'WEW')  # white ^ on the dark lens
        for x in range(7, 15): put(11, x, 'B'); put(12, x, 'C')
        for x in (5, 6, 15, 16): put(11, x, 'C')
        for x in (6, 15): put(12, x, 'C')
    g[15:19] = [list(r) for r in _legs(N, 22, 5, 15)]
    if N & {'wave', 'wave2', 'point'}:  # lift the right arm off the side
        for y in range(10, 15):
            for x in (18, 19): put(y, x, '.')
    if N & {'wave', 'wave2'}:
        hx = 19 if 'wave' in N else 20
        put(10, 18, 'B'); put(9, 18, 'B'); put(8, 19, 'B'); put(7, hx, 'B')
        for y in (5, 6):
            for x in (hx, hx + 1): put(y, x, 'H')
    if 'point' in N:  # arm straight out, hand holding the pointer stick
        for x in (18, 19, 20): put(10, x, 'B'); put(11, x, 'B')
        put(10, 21, 'H'); put(11, 21, 'H')
    return [''.join(r) for r in g]


# "bachi-cap": the first Bachi, a second avatar: teal body, navy merchant-marine
# peaked cap with a gold badge and black visor, little arms with tan hands. 18x18 grid.
_BCAP = ['.....NNNNNNNN.....', '....NNNNNNNNNN....', '...NNNNNNNNNNNN...', '...KKKKKGGKKKKK...', '..KKKKKKKKKKKKKK..',
         '....DBBBBBBBBD....', '...DBBBBBBBBBBD...', '...DBBEBBBBEBBD...', '...DBBEBBBBEBBD...', '..BDBBBBMMBBBBDB..',
         '.HBDBBCCCCCCBBDBH.', '.HHDBBCCCCCCBBDHH.', '...DBBBBBBBBBBD...', '....DDDDDDDDDD....'] + ['.' * 18] * 4
_BCAP_COL = {'D': (18, 52, 62), 'B': (36, 124, 136), 'C': (240, 232, 212), 'N': (30, 42, 84), 'K': (18, 18, 22), 'G': (236, 184, 58),
             'E': (16, 18, 22), 'M': (18, 52, 62), 'H': (226, 160, 104), 'J': (52, 96, 108), 'F': (24, 24, 30)}


def _bcap_pose(name):
    N = set(name.split('+')); g = [list(r) for r in _BCAP]
    def put(y, x, ch): g[y][x] = ch
    if N & {'blink', 'wink'}:
        for x in ((6, 11) if 'blink' in N else (11,)): put(7, x, 'B')
    if 'happy' in N:
        for x in (6, 11): put(7, x, 'E'); put(8, x, 'B'); put(8, x - 1, 'E'); put(8, x + 1, 'E')
        for x in range(7, 11): put(10, x, 'B')
        put(10, 5, 'C'); put(10, 12, 'C')  # U smile: corners up
    g[14:18] = [list(r) for r in _legs(N, 18, 4, 12)]
    if N & {'wave', 'wave2'}:
        for y, x in ((10, 15), (10, 16), (11, 15), (11, 16)): put(y, x, '.')
        put(9, 15, 'B'); put(8, 16, 'B'); hx = 16 if 'wave' in N else 17
        put(7, hx, 'B'); put(6, hx, 'H'); put(5, hx, 'H')
    if 'point' in N:
        for y, x in ((10, 16), (11, 15), (11, 16)): put(y, x, '.')
        put(9, 15, 'B'); put(9, 16, 'B'); put(9, 17, 'H'); put(10, 17, 'H')
    return [''.join(r) for r in g]


AVATARS = {
    'bachi': dict(pose=_bachi_pose, col=_BACHI_COL, size=0.0095,
                  flag=(18.6, 14.0),    # pole's left edge column, row where the hand grips it (right hand, hanging)
                  point=(21.5, 11.0),   # pointer hand centre (col, row) in the 'point' pose
                  seat=15),             # rows above the seat line: when sitting, this row rests on the edge
    'bachi-cap': dict(pose=_bcap_pose, col=_BCAP_COL, size=0.011, flag=(15.6, 11.5), point=(17.5, 9.6), seat=14),
}
AVATAR_ALIASES = {'me': 'bachi', 'mari': 'bachi', 'buddy': 'bachi', 'default': 'bachi', 'bachi-specs': 'bachi',
                  'cap': 'bachi-cap', 'captain': 'bachi-cap', 'mariner': 'bachi-cap', 'bachi-hat': 'bachi-cap', 'hat': 'bachi-cap'}


def avatar(name=None):
    n = str(name or 'bachi').strip().lower(); n = AVATAR_ALIASES.get(n, n)
    return n if n in AVATARS else 'bachi'


def avatar_px(W, name=None, size=None):
    return max(2, int(W * float(size or AVATARS[avatar(name)]['size'])))


_msp = {}
def mascot_img(pose, px, av='bachi'):
    av = avatar(av); k = (av, pose, int(px))
    if k not in _msp:
        A = AVATARS[av]; rows = A['pose'](pose); im = Image.new('RGBA', (len(rows[0]), len(rows)), (0, 0, 0, 0))
        for y, row in enumerate(rows):
            for x, ch in enumerate(row):
                if ch != '.': im.putpixel((x, y), A['col'][ch] + (255,))
        _msp[k] = im.resize((im.width * int(px), im.height * int(px)), Image.NEAREST)
    return _msp[k]


def _flag(px, text):
    t = text_img(text, px * 2.6, 'uib', (255, 255, 255)) if text else None
    fw = int(max(px * 7, (t.width + px * 2) if t else 0)); fh = int(px * 5); pole = int(px * 13)
    im = Image.new('RGBA', (fw + px, pole), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, px - 1, pole - 1], fill=(18, 52, 62, 255)); d.rectangle([px, 0, px + fw - 1, fh - 1], fill=BTERRA + (255,))
    if t: im.alpha_composite(t, (px + (fw - t.width) // 2, (fh - t.height) // 2))
    return im


def _button(px, pressed):
    im = Image.new('RGBA', (px * 6, px * 4), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rectangle([0, px * 3, px * 6 - 1, px * 4 - 1], fill=(110, 110, 116, 255))
    top = px * (2 if pressed else 1); d.rectangle([px, top, px * 5 - 1, px * 3 - 1], fill=(226, 54, 54, 255)); d.rectangle([px * 2, top, px * 4 - 1, top + px - 1], fill=(255, 120, 110, 255))
    return im


def parse_do(s):
    """'enter:0, goto@tool:1.2, click@tool:2, point@0.5/0.3:3' -> [(t, action, target)]"""
    out = []
    for part in str(s).split(','):
        part = part.strip()
        if ':' in part:
            a, t = part.rsplit(':', 1); name, _, arg = a.strip().partition('@')
            out.append((float(t), name.strip(), arg.strip()))
    return sorted(out, key=lambda r: r[0]) or [(0.0, 'idle', '')]


def add_target(c, name, box):
    """Effects register things Bachi can walk to / point at / click this frame: name -> (x, y, w, h) in pixels."""
    if not hasattr(c, 'targets'): c.targets = {}
    c.targets[name] = tuple(float(v) for v in box)


def resolve_target(c, arg):
    T = getattr(c, 'targets', {})
    if arg in T: return T[arg]
    if '/' in arg:
        a, b = (float(v) for v in arg.split('/')); return (a * c.W, b * c.H, 0.0, 0.0)
    return None


def add_body_targets(c):
    """shoulder-left / shoulder-right (frame sides) and shoulder (the one with more room): the top of the speaker's
    cut-out (person mask) a little beyond the face, so the avatar can sit there and move with the speaker. Falls back to the
    face box when the mask is empty there."""
    T = getattr(c, 'targets', {})
    if 'shoulder' in T or not hasattr(c, 'fx'): return
    W, H = c.W, c.H; m = getattr(c, 'm', None); pts = {}
    for name, sd in (('shoulder-left', -1), ('shoulder-right', 1)):
        xs, ys = clamp(c.fx + sd * c.fw * 0.82, W * 0.06, W * 0.94), None
        if m is not None and m.shape[:2] == (H, W):
            y0 = int(clamp(c.fy + c.fw * 0.45, 0, H - 1))
            for k in (0.82, 0.74, 0.66):
                xk = clamp(c.fx + sd * c.fw * k, W * 0.04, W * 0.96)
                x0, x1 = int(max(0, xk - c.fw * 0.06)), int(min(W, xk + c.fw * 0.06)) + 1
                col = m[y0:, x0:x1].mean(axis=1); hit = np.nonzero(col > 0.25)[0]  # soft mask edge = shoulder top
                if len(hit) and hit[0] < c.fw * 1.4: xs, ys = xk, y0 + float(hit[0]) - c.fw * 0.03; break
        if ys is None: ys = c.fy + c.fw * 1.05
        pts[name] = (xs, ys); add_target(c, name, (xs, ys, 0, 0))
    best = 'shoulder-left' if c.fx > W / 2 else 'shoulder-right'
    add_target(c, 'shoulder', pts[best] + (0, 0))


def _seat_at(box):
    bx, by, bw, bh = box
    return (bx, by) if bw == 0 and bh == 0 else (bx + bw / 2, by)   # a point, or the middle of a thing's top edge


def _stand_at(box, imw, from_x):
    bx, by, bw, bh = box
    if bw == 0 and bh == 0: return bx, by              # bare coordinates = where the speaker's feet go
    if from_x <= bx + bw / 2: return bx - imw * 0.62, by + bh   # beside the thing, on the side the speaker comes from
    return bx + bw + imw * 0.62, by + bh


def draw_mascot(c, lt, do, x0, feet, px, text='', d=1e9, flip=False, alpha=1.0, av='bachi'):
    """Draw the avatar (default Bachi) at time lt (seconds into its timeline). do = [(t, action, target)].
    Actions: enter, idle, walk, walk-left, hop, wave, wink, happy, flag, press, exit, sit (where the speaker stands: legs hang
    over the edge the speaker stood on), sit@T (hops onto T and sits: shoulder, shoulder-left/-right, card, sticker, 'x/y'),
    goto@T (walks there, jumps if the height changes), point@T (holds a pointer stick at it), click@T (taps it with
    the stick: ripple + a 'click' sound cue). T = a named target (tool, swatch, canvas, card, sticker, face) or 'x/y'
    fractions of the frame. x0 = home x, feet = y of the ground line."""
    W, H = c.W, c.H; speed = W * 0.24; x = x0; y = feet; pose = 'idle'; cur, la, arg = do[0][1], 0.0, ''
    av = avatar(av); imw = mascot_img('idle', px, av).width; moving, jump = False, 0.0; add_body_targets(c)
    for j, (t, a, g) in enumerate(do):
        t_end = do[j + 1][0] if j + 1 < len(do) else d
        if lt < t: break
        el = min(lt, t_end) - t; cur, la, arg = a, lt - t, g
        if a in ('walk', 'walk-left'): x += (-1 if a == 'walk-left' else 1) * speed * 0.66 * el
        elif a == 'exit': x += speed * el
        elif a == 'goto':
            box = resolve_target(c, g)
            if box:
                tx, ty = _stand_at(box, imw, x); dist = math.hypot(tx - x, ty - y); md = max(0.3, dist / speed)
                q = clamp(el / md); qe = ease_inout(q)
                if lt < t_end:
                    moving = q < 1
                    if abs(ty - y) > px * 2: jump = math.sin(math.pi * q) * (abs(ty - y) * 0.35 + px * 6)
                x, y = x + (tx - x) * qe, y + (ty - y) * qe
        elif a == 'sit' and g:
            box = resolve_target(c, g)
            if box:
                tx, ty = _seat_at(box); q = clamp(el / 0.45); qe = ease_inout(q)
                if lt < t_end and q < 1:
                    moving = True; jump = math.sin(math.pi * q) * (abs(ty - y) * 0.35 + px * 8)
                x, y = x + (tx - x) * qe, y + (ty - y) * qe
    if do[0][1] == 'enter':
        te = do[1][0] if len(do) > 1 else 0.6
        if lt < te: q = ease_out(lt / max(te, 0.05)); x = x0 - (1 - q) * (x0 + W * 0.12)
    y -= jump
    if cur in ('point', 'click'):
        box = resolve_target(c, arg)
        if box: _pointer(c, lt, la, cur, box, x, y, px, alpha, av); return
        cur = 'idle'
    if moving: pose = 'hop' if jump > px * 2 else ('walk1' if int(la * 8) % 2 == 0 else 'walk2')
    elif cur in ('walk', 'walk-left', 'enter', 'exit'): pose = 'walk1' if int(la * 8) % 2 == 0 else 'walk2'; y -= abs(math.sin(la * 25)) * px * 0.6
    elif cur == 'hop':
        p = (la % 0.55) / 0.55; y -= math.sin(math.pi * p) * px * 9; pose = 'hop' if 0.08 < p < 0.92 else 'idle'
    elif cur == 'wave': pose = 'wave' if int(la * 5) % 2 == 0 else 'wave2'
    elif cur == 'wink': pose = 'wink' if la < 0.5 else 'happy'
    elif cur == 'happy': pose = 'happy'
    elif cur == 'sit':
        pose = ('sit2' if int(la * 2.2) % 2 else 'sit') + ('+blink' if (lt % 2.7) > 2.55 else '')
    elif cur in ('flag', 'press'): pose = 'idle'
    else:
        pose = 'blink' if (lt % 2.7) > 2.55 else 'idle'; y -= (math.sin(lt * 5) > 0.6) * px * 0.5
    if cur == 'press': x += 0
    im = mascot_img(pose, px, av)
    if flip or cur == 'walk-left': im = im.transpose(Image.FLIP_LEFT_RIGHT)
    if cur == 'flag':
        fl = cached_flag(px, text); ky = ease_back(la / 0.3)
        fc, fr = AVATARS[av]['flag']; hand_y = y - im.height + px * fr  # pole held in the right hand
        comp(c, fl, x - im.width / 2 + px * fc, hand_y - fl.height * ky, alpha * clamp(la / 0.1))
    if cur == 'press':
        b = _button(px, int(la * 3) % 2 == 1); comp(c, b, x + im.width / 2 - px * 0.5, feet - b.height, alpha)
    top = y - px * AVATARS[av]['seat'] if pose.startswith('sit') else y - im.height  # sitting: seat row on y
    comp(c, im, x - im.width / 2, top, alpha)


STICK, STICK_TIP = (96, 64, 40), (236, 184, 58)
def _pointer(c, lt, la, cur, box, x, y, px, alpha, av='bachi'):
    """Bachi faces the target, arm out, a wooden pointer stick from the speaker's hand towards it. click = a jab that touches the
    target at la = 0.22 s, with a ripple there."""
    tcx, tcy = box[0] + box[2] / 2, box[1] + box[3] / 2
    left = tcx < x; im = mascot_img('point', px, av); pc, pr = AVATARS[av]['point']
    if left: im = im.transpose(Image.FLIP_LEFT_RIGHT)
    hx = x + (-1 if left else 1) * (px * pc - im.width / 2); hy = y - im.height + px * pr
    dx, dy = tcx - hx, tcy - hy; dist = max(1.0, math.hypot(dx, dy)); ux, uy = dx / dist, dy / dist
    reach = min(dist - px * 1.2, px * 20)
    if cur == 'point': L = max(px * 3, reach) * ease_out(la / 0.2)
    else:
        rest = max(px * 3, min(dist - px * 4, px * 14)); jab = clamp(1 - abs(la - 0.22) / 0.1)
        L = (rest + (dist - rest) * jab) * ease_out(la / 0.12)
    comp(c, im, x - im.width / 2, y - im.height, alpha)
    if L > px:
        x1, y1 = hx + ux * L, hy + uy * L; pad = px * 2
        bx0, by0 = int(min(hx, x1) - pad), int(min(hy, y1) - pad)
        lay = Image.new('RGBA', (int(abs(x1 - hx) + 2 * pad) + 2, int(abs(y1 - hy) + 2 * pad) + 2), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
        d.line([(hx - bx0, hy - by0), (x1 - bx0, y1 - by0)], fill=STICK + (255,), width=max(3, int(px * 0.65)))
        r = px * 0.75; d.ellipse([x1 - bx0 - r, y1 - by0 - r, x1 - bx0 + r, y1 - by0 + r], fill=STICK_TIP + (255,))
        comp(c, lay, bx0, by0, alpha)
    if cur == 'click':
        q = (la - 0.22) / 0.4
        if 0 <= q <= 1:
            R = px * (1.5 + 7 * ease_out(q)); lay = Image.new('RGBA', (int(R * 2 + 8), int(R * 2 + 8)), (0, 0, 0, 0))
            ImageDraw.Draw(lay).ellipse([4, 4, R * 2 + 4, R * 2 + 4], outline=BTERRA + (int(255 * (1 - q)),), width=max(3, int(px * 0.6)))
            comp(c, lay, tcx - R - 4, tcy - R - 4, alpha)


# Sound cues each effect leaves (fx.py writes <output>_sfx_cues.json next to a rendered video).
def _cues_mascot(f):
    return [{'t': round(f.start + t + 0.22, 3), 'type': 'click', 'g': 0.6} for t, a, g in parse_do(f.o.get('do', '')) if a == 'click']
def _cues_ui(f):
    tk = [float(v) for v in str(f.o.get('ticks', '')).split('|') if v.strip()]
    t1, t2, t3 = (tk + [f.start + 0.35, f.start + 0.95, f.start + 1.55][len(tk):])[:3]
    return [{'t': t1, 'type': 'click', 'g': 0.55}, {'t': t2, 'type': 'whoosh', 'g': 0.35}, {'t': round(t3 + 0.05, 3), 'type': 'pop', 'g': 0.5}]
def _cues_sticker(f):
    lead = 0.42 if str(f.o.get('mascot', '0')) in ('1', 'true', 'yes') else 0.0
    return [{'t': round(f.start + lead + 0.14, 3), 'type': 'pop', 'g': 0.55}]
SFX_CUES_FN = {'mascot': _cues_mascot, 'ui-mock': _cues_ui, 'pop-sticker': _cues_sticker}


_flc = {}
def cached_flag(px, text):
    k = (px, text)
    if k not in _flc: _flc[k] = _flag(px, text)
    return _flc[k]


@effect('mascot', 'our pixel buddy Bachi walks, hops, waves, winks, holds a flag or presses a button (do="enter:0,wave:1,wink:2")')
def fx_mascot(c, e):
    al = fade(c, e, 0.15); W, H = c.W, c.H; av = avatar(e.o.get('avatar')); px = avatar_px(W, av, e.o.get('size'))
    pos = str(e.o.get('pos', 'card' if getattr(c, 'card_top', None) else 'bottom-right'))
    if pos == 'card': x0, feet = W * 0.15, getattr(c, 'card_top', H * 0.765) + px * 0.5
    elif pos == 'bottom-left': x0, feet = W * 0.16, H * 0.94
    elif pos == 'bottom-right': x0, feet = W * 0.84, H * 0.94
    else: fx_, fy_ = (float(v) for v in pos.replace('/', ',').split(',')); x0, feet = W * fx_, H * fy_
    if 'face' not in getattr(c, 'targets', {}): add_target(c, 'face', (c.fx - c.fw / 2, c.fy - c.fw * 0.6, c.fw, c.fw * 1.2))
    draw_mascot(c, c.lt, parse_do(e.o.get('do', 'enter:0,idle:0.6,wave:1.2,wink:2.2')), x0, feet, px, e.o.get('text', ''), e.d, alpha=al, av=av)


# ---------- pop-up stickers ----------
def _sticker(c, lab, val, style):
    W = c.W; S = W * 0.145
    if style == 'accent':
        lt_ = spaced(lab.upper(), S * 0.2, 'uib', (255, 240, 232)); vt = text_img(val, S * 0.62, 'uib', (255, 255, 255))
        fill, line, lw = BTERRA + (255,), (255, 255, 255, 255), max(3, int(W / 260))
    else:
        lt_ = spaced(lab.upper(), S * 0.17, 'uib', BGREY); vt = text_img(val, S * 0.56, 'didoneib', BTERRA)
        fill, line, lw = (255, 255, 255, 255), (226, 222, 216, 255), max(2, int(W / 480))
    padx, pady = S * 0.24, S * 0.14
    w = int(max(lt_.width, vt.width) + 2 * padx); h = int(lt_.height + vt.height * 0.82 + 2 * pady)
    card = rrect(w, h, S * 0.2, fill, line, lw)
    card.alpha_composite(lt_, (int(padx), int(pady)))
    card.alpha_composite(vt, (int(padx - vt.width * 0.03), int(pady + lt_.height - vt.height * 0.16)))
    out = shadowed(card, int(W / 70), int(W / 150), 90)
    mw = W * 0.44  # two stickers must fit side by side beside the face
    if out.width > mw: out = out.resize((int(mw), int(out.height * mw / out.width)), Image.LANCZOS)
    return out


def _puff(c, x, y, p, R):
    if p <= 0 or p > 0.75: return
    al = 1 - clamp((p - 0.25) / 0.4); g = ease_out(p / 0.3)
    lay = Image.new('RGBA', (int(R * 3.4), int(R * 3.4)), (0, 0, 0, 0)); d = ImageDraw.Draw(lay); o = R * 1.7
    rng = np.random.default_rng(7)
    for j in range(9):
        a = j / 9 * math.tau + rng.uniform(-0.3, 0.3); dist = R * (0.15 + 0.55 * g) * rng.uniform(0.6, 1.0)
        rr = R * rng.uniform(0.32, 0.5) * (0.4 + 0.6 * g) * (1 - 0.3 * clamp((p - 0.3) / 0.4))
        cx, cy = o + math.cos(a) * dist, o + math.sin(a) * dist * 0.75
        d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=(222, 218, 212, 255), outline=(186, 181, 174, 255), width=max(2, int(R / 28)))
        d.ellipse([cx - rr * 0.75, cy - rr * 0.85, cx + rr * 0.55, cy + rr * 0.35], fill=(242, 240, 236, 255))
    comp(c, lay, x - o, y - o, al)


@effect('pop-sticker', 'a puff of smoke pops a tilted sticker beside your chin (text="LABEL|Value", style=light|accent, side=left|right)')
def fx_pop_sticker(c, e):
    W, H = c.W, c.H; al = fade(c, e, 0.15)
    lab, val = (str(e.o.get('text', 'HARNESS|Claude')).split('|') + [''])[:2]
    style = e.o.get('style', 'light'); side = -1 if e.o.get('side', 'left') == 'left' else 1
    st = cached(e, 'st', lambda: _sticker(c, lab, val, style))
    x = float(e.o['x']) * W if 'x' in e.o else c.fx + side * (W * float(e.o.get('dx', 0.03)) + st.width / 2)
    x = clamp(x, W * 0.04 + st.width / 2, W * 0.96 - st.width / 2)
    y = float(e.o['y']) * H if 'y' in e.o else clamp(c.fy + c.fw * float(e.o.get('dy', 1.5)), H * 0.55, H * 0.86)
    rot = float(e.o.get('tilt', 5 if side < 0 else -3))
    lead = 0.42 if str(e.o.get('mascot', '0')) in ('1', 'true', 'yes') else 0.0
    if lead and c.lt < lead:
        av = avatar(e.o.get('avatar')); px = avatar_px(W, av); q = ease_inout(c.lt / lead); sx = (W * 1.08 if side > 0 else -W * 0.08)
        mx = sx + (x - sx) * q; my = H * 0.98 + (y + px * 9 - H * 0.98) * q - math.sin(math.pi * q) * H * 0.12
        im = mascot_img('hop', px, av); comp(c, im if side < 0 else im.transpose(Image.FLIP_LEFT_RIGHT), mx - im.width / 2, my - im.height, al)
    p = c.lt - lead
    _puff(c, x, y, p, st.width * 0.36)
    add_target(c, 'sticker', (x - st.width / 2, y - st.height / 2, st.width, st.height))
    k = pop(c, lead + 0.14, 0.32)
    if k > 0: place(c, st, x, y, 0.3 + 0.7 * k, rot, al * clamp((p - 0.14) / 0.06), guard=True)
    for j, (ux, uy, sz) in enumerate(((0.47, -0.42, 0.16), (0.56, 0.1, 0.11), (-0.5, -0.38, 0.12), (0.2, 0.55, 0.09))):
        q = clamp((p - 0.28 - j * 0.07) / 0.55)
        if 0 < q < 1:
            s = math.sin(math.pi * q); im = star4(st.width * sz)
            place(c, im, x + ux * st.width, y + uy * st.height, 0.2 + 0.8 * s, q * 40, al * s)


# ---------- post card ----------
def _icon(kind, s, col):
    im = Image.new('RGBA', (int(s), int(s)), (0, 0, 0, 0)); d = ImageDraw.Draw(im); w = max(2, int(s / 9)); C = tuple(col) + (255,)
    if kind == 'reply': d.rounded_rectangle([s * 0.1, s * 0.15, s * 0.9, s * 0.72], s * 0.3, outline=C, width=w); d.polygon([(s * 0.3, s * 0.68), (s * 0.3, s * 0.92), (s * 0.5, s * 0.7)], fill=C)
    elif kind == 'repost':
        d.line([(s * 0.12, s * 0.62), (s * 0.12, s * 0.3), (s * 0.75, s * 0.3)], fill=C, width=w); d.polygon([(s * 0.72, s * 0.16), (s * 0.92, s * 0.3), (s * 0.72, s * 0.44)], fill=C)
        d.line([(s * 0.88, s * 0.38), (s * 0.88, s * 0.7), (s * 0.25, s * 0.7)], fill=C, width=w); d.polygon([(s * 0.28, s * 0.56), (s * 0.08, s * 0.7), (s * 0.28, s * 0.84)], fill=C)
    elif kind == 'views':
        for j, hh in enumerate((0.35, 0.6, 0.85)): d.rectangle([s * (0.15 + 0.27 * j), s * (0.9 - hh), s * (0.15 + 0.27 * j) + w * 1.3, s * 0.9], fill=C)
    elif kind == 'save': d.polygon([(s * 0.22, s * 0.1), (s * 0.78, s * 0.1), (s * 0.78, s * 0.9), (s * 0.5, s * 0.68), (s * 0.22, s * 0.9)], outline=C, width=w)
    return im


@effect('post-card', 'Split: you in a card below, a social post above types in, the name is highlighted, the counts tick up')
def fx_post_card(c, e):
    builds_split(c, e); W = c.W; px0, py0, px1, py1 = c.plate
    al = clamp(c.lt / 0.12); cw = px1 - px0; S = W * float(e.o.get('text_size', 0.044))
    name, handle = e.o.get('name', 'Your Channel'), e.o.get('handle', '@your.handle')
    date = e.o.get('date', ''); body = str(e.o.get('text', 'Your post text goes here.'))
    hl = {w.strip().lower() for w in str(e.o.get('hl', '')).split('|') if w.strip()}
    no_stats = str(e.o.get('stats', '')).strip().lower() in ('', 'none', 'off', '0')  # only show real numbers
    stats = (str(e.o.get('stats', '')).split('|') + ['0'] * 5)[:5]
    fb = font('ui', S * 1.02); words = body.split(' ')
    padx = S * 1.0; tw = cw - 2 * padx
    lines = cached(e, 'wrap', lambda: _wrap(words, fb, tw))
    lh = S * 1.42; head_h = S * 3.0; stat_h = S * (0.4 if no_stats else 2.2)
    ch = int(head_h + len(lines) * lh + stat_h + S * 1.0)
    cy0 = py0 + max(0, (py1 - py0 - ch) / 2)
    card = rrect(cw, ch, S * 1.0, (255, 255, 255, 255), BTERRA + (255,), max(3, int(W / 300)))
    d = ImageDraw.Draw(card)
    av = S * 1.9; ax, ay = padx, S * 0.85
    d.ellipse([ax, ay, ax + av, ay + av], fill=(24, 24, 26, 255)); d.text((ax + av / 2, ay + av / 2), name[:1].upper(), font=font('uib', av * 0.5), fill=(255, 255, 255, 255), anchor='mm')
    d.text((ax + av + S * 0.5, ay + av * 0.3), name, font=font('uib', S * 0.95), fill=BINK + (255,), anchor='lm')
    d.text((ax + av + S * 0.5, ay + av * 0.75), handle + (f'  ·  {date}' if date else ''), font=font('ui', S * 0.78), fill=BGREY + (255,), anchor='lm')
    xs = S * 1.45; xx = cw - padx - xs
    d.rounded_rectangle([xx, ay + av * 0.1, xx + xs, ay + av * 0.1 + xs], xs * 0.25, fill=(18, 18, 20, 255))
    d.text((xx + xs / 2, ay + av * 0.1 + xs / 2), 'X', font=font('uib', xs * 0.62), fill=(255, 255, 255, 255), anchor='mm')
    tdur = float(e.o.get('type', max(0.8, min(2.4, len(body) / 55)))); t0 = 0.22
    shown = int(len(body) * clamp((c.lt - t0) / tdur)); n = 0; y = head_h
    for ln in lines:
        x = padx
        for wd in ln:
            k = max(0, min(len(wd), shown - n)); n += len(wd) + 1
            if k <= 0: x += fb.getlength(wd + ' '); continue
            part = wd[:k]; core = _re.sub(r'[^\w-]', '', wd).lower()
            if core in hl and k == len(wd):
                wl = fb.getlength(wd); d.rounded_rectangle([x - S * 0.12, y - S * 0.05, x + wl + S * 0.12, y + S * 1.22], S * 0.22, fill=(251, 226, 218, 255))
                d.text((x, y), part, font=fb, fill=BTERRA + (255,))
            else: d.text((x, y), part, font=fb, fill=BINK + (255,))
            x += fb.getlength(wd + ' ')
        y += lh
    p =ease_out((c.lt - t0 - tdur * 0.4) / (tdur * 0.6 + 0.9)); sy = ch - stat_h * 0.62; isz = S * 0.95
    for j, (kind, val) in enumerate(zip(('reply', 'repost', 'heart', 'views', 'save'), [] if no_stats else stats)):
        sx = padx + j * (cw - 2 * padx) / 5
        liked = kind == 'heart' and p > 0.55; col = (233, 48, 82) if liked else BGREY
        ic = heart(int(isz), col) if kind == 'heart' else _icon(kind, isz, col)
        card.alpha_composite(ic, (int(sx), int(sy - isz / 2)))
        d.text((sx + isz * 1.3, sy), fmt_count(val, p), font=font('ui', S * 0.78), fill=col + (255,), anchor='lm')
    place(c, shadowed(card, int(W / 60), int(W / 140), 70), (px0 + px1) / 2, cy0 + ch / 2, 1.0, 0, al)
    add_target(c, 'card', (px0, cy0, cw, ch))
    if e.o.get('mascot'): draw_mascot(c, c.lt, parse_do(e.o['mascot']), W * 0.15, c.card_top + 1, avatar_px(W, e.o.get('avatar')), e.o.get('flag', ''), e.d, av=avatar(e.o.get('avatar')))


def _wrap(words, f, maxw):
    lines, w, sp = [[]], 0.0, f.getlength(' ')
    for wd in words:
        L = f.getlength(wd)
        if lines[-1] and w + sp + L > maxw: lines.append([]); w = 0.0
        w += (sp if lines[-1] else 0) + L; lines[-1].append(wd)
    return lines


# ---------- word-synced app mock ----------
def _swatch_icon(d, kind, x, y, w, h, col):
    cx, cy, s = x + w / 2, y + h / 2, h * 0.28; C = tuple(col) + (255,)
    if kind == 'burst':
        for a in range(8):
            r = math.radians(a * 22.5 * 2); d.line([(cx - math.cos(r) * s, cy - math.sin(r) * s), (cx + math.cos(r) * s, cy + math.sin(r) * s)], fill=C, width=max(2, int(h / 16)))
    elif kind == 'ring': d.ellipse([cx - s, cy - s, cx + s, cy + s], outline=C, width=max(2, int(h / 14)))
    elif kind == 'spark': n = s * 0.28; d.polygon([(cx, cy - s), (cx + n, cy - n), (cx + s, cy), (cx + n, cy + n), (cx, cy + s), (cx - n, cy + n), (cx - s, cy), (cx - n, cy - n)], fill=C)
    elif kind == 'dot': d.ellipse([cx - s * 0.5, cy - s * 0.5, cx + s * 0.5, cy + s * 0.5], fill=C)
    elif kind == 'pill': d.rounded_rectangle([cx - s * 1.2, cy - s * 0.32, cx + s * 1.2, cy + s * 0.32], s * 0.3, fill=C)
    elif kind == 'line': d.rounded_rectangle([cx - s * 1.4, cy - s * 0.12, cx + s * 1.4, cy + s * 0.12], s * 0.1, fill=C)


_SW = [((217, 101, 75), 'burst', (255, 255, 255)), ((110, 110, 112), 'ring', (255, 255, 255)), ((150, 140, 214), 'spark', (225, 225, 255)),
       ((226, 240, 196), 'dot', (130, 130, 128)), ((250, 214, 224), 'pill', (232, 150, 172)), ((246, 240, 232), 'line', (238, 178, 152))]


@effect('ui-mock', 'Split: an app screen acts out your words - a cursor picks a template, a token flies to the tool, the canvas fills')
def fx_ui_mock(c, e):
    builds_split(c, e); W = c.W; px0, py0, px1, py1 = c.plate; t = c.t
    tk = [float(v) for v in str(e.o.get('ticks', '')).split('|') if v.strip()]
    st = e.start
    t1, t2, t3 = (tk + [st + 0.35, st + 0.95, st + 1.55][len(tk):])[:3]
    pw, ph = int(px1 - px0), int(py1 - py0); lay = Image.new('RGBA', (pw, ph), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    u = W / 100.0
    d.text((u * 2, u * 1.5), e.o.get('label', '300+ templates'), font=font('uib', u * 3.3), fill=(96, 92, 88, 255), anchor='lm')
    sw, sh, g = u * 13, u * 7.6, u * 1.4; sx0, sy0 = u * 2, u * 4.2
    picked = t >= t1
    boxes = []
    for j, (fill, kind, icol) in enumerate(_SW):
        x = sx0 + (j % 3) * (sw + g); y = sy0 + (j // 3) * (sh + g); boxes.append((x, y))
        press = 0.9 if (j == 0 and t1 <= t < t1 + 0.12) else 1.0
        cx, cy = x + sw / 2, y + sh / 2; ww, hh = sw * press, sh * press
        d.rounded_rectangle([cx - ww / 2, cy - hh / 2, cx + ww / 2, cy + hh / 2], u * 1.2, fill=fill + (255,), outline=((255, 255, 255, 255) if j else None), width=0)
        _swatch_icon(d, kind, cx - ww / 2, cy - hh / 2, ww, hh, icol)
        if j == 0 and picked: d.rounded_rectangle([x - u * 0.6, y - u * 0.6, x + sw + u * 0.6, y + sh + u * 0.6], u * 1.6, outline=BTERRA + (255,), width=max(3, int(u * 0.45)))
    bw, bh = u * 22, u * 17; bx, by = pw - u * 2 - bw, sy0 - u * 1.2
    hit = t >= t2 + 0.32; pulse = 1 + 0.06 * math.sin(math.pi * clamp((t - t2 - 0.32) / 0.25))
    for k in range(14):
        xx = sx0 + 3 * (sw + g) + u * 0.6 + k * u * 1.15
        if xx < bx - u: d.ellipse([xx, sy0 + sh * 0.9, xx + u * 0.45, sy0 + sh * 0.9 + u * 0.45], fill=(186, 182, 176, 255))
    btn = rrect(bw, bh, u * 2.2, (255, 255, 255, 255), (BTERRA + (255,)) if hit else (230, 226, 220, 255), max(2, int(u * (0.45 if hit else 0.2))))
    bd = ImageDraw.Draw(btn); tool = e.o.get('tool', 'Claude')
    icon = e.o.get('icon')
    if icon and os.path.exists(icon):
        ic = cached(e, 'icon', lambda: Image.open(icon).convert('RGBA')); s_ = (bh * 0.42) / ic.height
        ic2 = ic.resize((max(1, int(ic.width * s_)), int(ic.height * s_)), Image.LANCZOS); btn.alpha_composite(ic2, (int((bw - ic2.width) / 2), int(bh * 0.1)))
    else:
        r = bh * 0.17; bd.ellipse([bw / 2 - r, bh * 0.3 - r, bw / 2 + r, bh * 0.3 + r], fill=BTERRA + (255,)); bd.text((bw / 2, bh * 0.3), tool[:1].upper(), font=font('uib', r * 1.1), fill=(255, 255, 255, 255), anchor='mm')
    bd.text((bw / 2, bh * 0.74), tool, font=font('uib', min(u * 3.6, (bw * 0.86) / max(1, len(tool)) * 1.7)), fill=BINK + (255,), anchor='mm')
    lay.alpha_composite(shadowed(btn, int(u * 1.2), int(u * 0.5), 60).resize((int((bw + 4 * u * 1.2 + u) * pulse), int((bh + 4 * u * 1.2 + u) * pulse)), Image.LANCZOS),
                        (int(bx + bw / 2 - (bw + 4 * u * 1.2 + u) * pulse / 2), int(by + bh / 2 - (bh + 4 * u * 1.2 + u) * pulse / 2)))
    cy0 = sy0 + 2 * sh + g + u * 3; cx0, cx1, cy1 = u * 0, pw, ph - u * 0.5
    d.rounded_rectangle([cx0, cy0, cx1 - 1, cy1], u * 2.4, fill=(255, 255, 255, 255), outline=BTERRA + (255,), width=max(3, int(u * 0.45)))
    ix0, iy0, ix1, iy1 = cx0 + u * 2.4, cy0 + u * 2.2, cx1 - u * 2.4, cy0 + (cy1 - cy0) * 0.6
    d.rounded_rectangle([ix0, iy0, ix1, iy1], u * 1.6, fill=(250, 236, 226, 255))
    fill = clamp((t - t3) / 0.25)
    if fill <= 0:
        for k in range(int((ix1 - ix0) / (u * 1.6))):
            xx = ix0 + u * 1 + k * u * 1.6; d.line([(xx, iy0 + u), (xx + u * 0.7, iy0 + u)], fill=(206, 196, 188, 255), width=2); d.line([(xx, iy1 - u), (xx + u * 0.7, iy1 - u)], fill=(206, 196, 188, 255), width=2)
        for k in range(3): yy = iy1 + u * 3 + k * u * 3; d.line([(ix0 + u, yy), (ix1 - u, yy)], fill=BLINE + (255,), width=max(2, int(u * 0.35)))
    else:
        bs = (iy1 - iy0) * 0.62 * ease_back(fill); bcx, bcy = ix0 + (iy1 - iy0) * 0.55, (iy0 + iy1) / 2
        d.ellipse([bcx - bs * 0.7, bcy - bs * 0.7, bcx + bs * 0.7, bcy + bs * 0.7], fill=(246, 214, 200, 255))
        _swatch_icon(d, 'burst', bcx - bs * 1.2, bcy - bs * 1.2, bs * 2.4, bs * 2.4, BTERRA)
        title = e.o.get('result', 'Launch day|Now live').split('|'); tt = title[0]; kk = int(len(tt) * clamp((t - t3 - 0.1) / 0.45))
        tf = font('didoneib', u * 5.2); tx = bcx + bs * 1.1
        d.text((tx, bcy - u * 1.2), tt[:kk], font=tf, fill=BINK + (255,), anchor='lm')
        if len(title) > 1 and t > t3 + 0.5:
            pf = font('uib', u * 2.1); pwid = pf.getlength(title[1]) + u * 3; pk = ease_back((t - t3 - 0.5) / 0.25)
            d.rounded_rectangle([tx, bcy + u * 2.6, tx + pwid * pk, bcy + u * 2.6 + u * 3.6], u * 1.8, fill=(20, 20, 22, 255))
            if pk > 0.8: d.text((tx + u * 1.5, bcy + u * 4.4), title[1], font=pf, fill=(255, 255, 255, 255), anchor='lm')
        ty = iy1 + (cy1 - iy1) * 0.5; d.line([(ix0 + u, ty), (ix1 - u, ty)], fill=(206, 200, 192, 255), width=max(2, int(u * 0.3)))
        for k in range(9):
            xx = ix0 + u * 2 + k * (ix1 - ix0 - u * 4) / 8; r = u * (0.55 if k % 2 else 0.8)
            d.ellipse([xx - r, ty - r + (u if k % 3 == 1 else 0), xx + r, ty + r + (u if k % 3 == 1 else 0)], fill=(BTERRA if k % 2 else BINK) + (255,))
        ph_ = ix0 + u + (ix1 - ix0 - u * 2) * clamp((t - t3 - 0.2) / max(0.6, e.end - t3 - 0.3))
        d.line([(ph_, ty - u * 2.4), (ph_, ty + u * 2.4)], fill=BTERRA + (255,), width=max(3, int(u * 0.5)))
    add_target(c, 'swatch', (px0 + boxes[0][0], py0 + boxes[0][1], sw, sh)); add_target(c, 'tool', (px0 + bx, py0 + by, bw, bh))
    add_target(c, 'canvas', (px0 + cx0, py0 + cy0, cx1 - cx0, cy1 - cy0))
    comp(c, lay, px0, py0, clamp(c.lt / 0.1))
    q = clamp((t - t2) / 0.32)
    if 0 < q < 1:
        a0x, a0y = px0 + boxes[0][0] + sw / 2, py0 + boxes[0][1] + sh / 2; a1x, a1y = px0 + bx + bw / 2, py0 + by + bh * 0.3
        qq = ease_inout(q); tx_, ty_ = a0x + (a1x - a0x) * qq, a0y + (a1y - a0y) * qq - math.sin(math.pi * qq) * u * 9
        tok = cached(e, 'tok', lambda: shadowed(rrect(u * 5, u * 5, u * 1.2, BTERRA + (255,)), int(u * 0.8), int(u * 0.4), 90))
        place(c, tok, tx_, ty_, 1 - 0.3 * qq, qq * 90)
    cu = cached(e, 'cu', lambda: cursor(u * 4.2))
    tgt = (px0 + boxes[0][0] + sw * 0.62, py0 + boxes[0][1] + sh * 0.62)
    m = ease_inout((t - (e.start + 0.02)) / max(0.15, t1 - e.start - 0.05)); fx_, fy_ = W * 0.9 + (tgt[0] - W * 0.9) * m, c.card_top + (tgt[1] - c.card_top) * m
    place(c, cu, fx_ + cu.width * 0.42, fy_ + cu.height * 0.36, 0.88 if t1 <= t < t1 + 0.12 else 1.0, 0, clamp(c.lt / 0.1))
    if e.o.get('mascot'): draw_mascot(c, c.lt, parse_do(e.o['mascot']), W * 0.15, c.card_top + 1, avatar_px(W, e.o.get('avatar')), e.o.get('flag', ''), e.d, av=avatar(e.o.get('avatar')))
