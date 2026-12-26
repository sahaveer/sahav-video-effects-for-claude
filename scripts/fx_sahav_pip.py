# SahavEffects PiP pack (87 head-pop). Exec'd by fx.py after fx_builds.py.
# head-pop: the speaker sits in a box and the top of the speaker's head sticks out above its edge, in front of the outline.
#   shape=card (default, wide lower split card) | br | bl (corner PiP)
#   clip=path   video or image for the rest of the frame. plate=1 (card): clip in a second card above the speaker. No clip: navy.
#   pop=        how far the hair top rises above the box edge, fraction of frame height (card 0.045, corner 0.035)
#   card_top=   (card) default 0.625    bottom= box_w= box_h= (corner)    accent=#hex outline, default blue
#   fit=1       (card) box only as wide as the scaled footage, so no mirrored edges when the speaker is smaller than the box
# The speaker is never drawn larger than the recording (scale <= 1). The card carries no text.
# The outline and glow break around the speaker's head, so no line ever runs through it.

def _hp_media(e, t):
    p = e.o['clip']; st = e.state.setdefault('media', {})
    if not os.path.isfile(p): raise FileNotFoundError(f'head-pop: clip not found: {p}')
    if p.lower().endswith(('.png', '.jpg', '.jpeg')):
        if 'im' not in st: st['im'] = cv2.imread(p, cv2.IMREAD_COLOR)
    else:
        if 'cap' not in st:
            cap = cv2.VideoCapture(p)
            st.update(cap=cap, k=-1, fps=cap.get(cv2.CAP_PROP_FPS) or 30.0)
        want = max(0, int(round(t * st['fps'])))
        while st['k'] < want:
            ok, f = st['cap'].read()
            if not ok: break
            st['k'] += 1; st['im'] = f
    return cv2.cvtColor(st['im'], cv2.COLOR_BGR2RGB)


def _hp_cover(im, w, h, top=False):
    k = max(w / im.shape[1], h / im.shape[0])
    im = cv2.resize(im, (max(w, int(round(im.shape[1] * k))), max(h, int(round(im.shape[0] * k)))), interpolation=cv2.INTER_AREA)
    y, x = 0 if top else (im.shape[0] - h) // 2, (im.shape[1] - w) // 2
    return im[y:y + h, x:x + w].astype(np.float32) / 255


@effect('head-pop', 'you in a card or corner box, the top of your head sticking out above its edge')
def fx_head_pop(c, e):
    W, H = c.W, c.H; shape = str(e.o.get('shape', 'card')); corner = shape in ('br', 'bl')
    if corner:
        bw_, bh_ = W * float(e.o.get('box_w', 0.46)), H * float(e.o.get('box_h', 0.27))
        y1 = H * float(e.o.get('bottom', 0.80)); y0 = y1 - bh_
        x0 = W * 0.945 - bw_ if shape == 'br' else W * 0.055; x1 = x0 + bw_
        pop = H * float(e.o.get('pop', 0.035)); r = W * 0.035
    else:
        x0, x1, y0, y1 = W * 0.055, W * 0.945, H * float(e.o.get('card_top', 0.625)), H * 1.04
        pop = H * float(e.o.get('pop', 0.045)); r = W * 0.037
    if 'lock' not in e.state:      # size and height are fixed at the first frame, so the box never breathes
        s = clamp((x1 - x0) * (0.40 if corner else 0.235) / max(c.fw, 1.0), (x1 - x0) / W * (1.0 if corner else 0.86 if str(e.o.get('fit', '0')) == '1' else 1.006), 1.0)   # card: never narrower than the box, else a mirrored second face (fit=1 narrows the box instead)
        half = int(max(4, c.fw * 0.6)); cx = int(clamp(c.fx, half, W - half))
        rows = np.where((c.m[:, cx - half:cx + half] > 0.6).sum(1) > c.fw * 0.12)[0]
        hair = float(rows[0]) if len(rows) else c.fy - c.fw
        e.state['lock'] = (s, y0 - pop - hair * s)
    s, ty = e.state['lock']
    fit = not corner and str(e.o.get('fit', '0')) == '1' and s * W < x1 - x0
    if fit: x0, x1 = (W - s * W) / 2, (W + s * W) / 2
    tx = x0 if fit else (x0 + x1) / 2 - c.fx * s
    if not fit and s * W >= x1 - x0: tx = clamp(tx, x1 - s * W, x0)
    M = np.float32([[s, 0, tx], [0, s, ty]])
    img = cv2.warpAffine(c.img, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    pm = cv2.warpAffine(c.m, M, (W, H), flags=cv2.INTER_LINEAR)
    fine = guided(cv2.cvtColor(img, cv2.COLOR_RGB2GRAY), pm, r=max(2, W // 180), eps=4e-4)   # hair edge at output size
    T = np.float32(rgb(e.o.get('accent'), None) if e.o.get('accent') else (47, 107, 255)) / 255; lw = max(2.0, W / 230)
    rows_ = np.arange(H, dtype=np.float32)[:, None]; cols_ = np.arange(W, dtype=np.float32)[None, :]

    def card(out, d, inner, clear=0.0):     # clear: where the outline and glow stay off (the speaker's head)
        m = np.clip(0.5 - d, 0, 1)[..., None]; out = out * (1 - m) + inner * m
        glow = (np.exp(-np.maximum(d, 0) / (W * 0.014)) * (d > 0) * 0.30 * (1 - clear))[..., None]
        ring = (np.clip(lw / 2 + 0.5 - np.abs(d + lw / 2), 0, 1) * (1 - clear))[..., None]
        out = out * (1 - glow) + T * glow
        return out * (1 - ring) + T * ring

    plate = not corner and str(e.o.get('plate', '0')) == '1'
    bg = np.ones((H, W, 3), np.float32) * (np.float32((5, 10, 24)) / 255)
    if e.o.get('clip') and not plate: bg = _hp_cover(_hp_media(e, c.lt), W, H)
    if plate and e.o.get('clip'):
        px, py = int(round(x0)), int(round(H * 0.151)); pw = int(round(x1 - x0)); ph = int(round(y0 - pop - H * 0.012)) - py
        lay = np.zeros((H, W, 3), np.float32); lay[py:py + ph, px:px + pw] = _hp_cover(_hp_media(e, c.lt), pw, ph, top=True)
        bg = card(bg, rect_sdf(W, H, px, py, px + pw, py + ph, r), lay)
    d = rect_sdf(W, H, x0, y0, x1, y1, r)
    # The border never crosses the speaker's head (turned left / right, thin side hair): it stops a few pixels short of it
    g = int(lw * 2) | 1
    clear = cv2.GaussianBlur(cv2.dilate((pm > 0.25).astype(np.float32), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * g + 1, 2 * g + 1))), (0, 0), lw)
    chin = c.fy * s + ty + c.fw * s * 0.5      # head only: the border stays whole around the speaker's shoulders and along the bottom
    clear = clear * np.clip((chin - rows_) / (H * 0.012), 0, 1)
    out = card(bg.copy(), d, img, clear)
    # the head: in front of the outline, only above the box edge and only between its sides
    side = np.clip((cols_ - x0) / 3.0, 0, 1) * np.clip((x1 - cols_) / 3.0, 0, 1)
    a = np.clip((cv2.erode(fine, np.ones((3, 3), np.uint8)) - 0.66) * 3.2, 0, 1) * np.clip((y0 + r + lw * 2 - rows_) / 3.0, 0, 1) * side
    out = out * (1 - a[..., None]) + img * a[..., None]
    rise = (1 - ease_out(c.lt / 0.22)) * H * 0.03      # entrance: box and head slide up together, background stays
    if rise > 0.5:
        N = np.float32([[1, 0, 0], [0, 1, rise]])
        al = np.maximum(np.clip(0.5 - d, 0, 1), a).astype(np.float32)
        al = cv2.warpAffine(al, N, (W, H))[..., None]
        out = cv2.warpAffine(out, N, (W, H), borderMode=cv2.BORDER_REPLICATE) * al + bg * (1 - al)
    c.img = out.astype(np.float32)
    c.m = np.maximum(a, pm * np.clip(0.5 - d, 0, 1)).astype(np.float32)
    c.fx, c.fy, c.fw = c.fx * s + tx, c.fy * s + ty + rise, c.fw * s
    if not e.state.get('logged'):
        e.state['logged'] = 1
        print(f'head-pop {shape}: scale {s:.3f} (1 = as recorded), box top {y0 / H:.3f}, hair pop {pop / H:.3f}', flush=True)


