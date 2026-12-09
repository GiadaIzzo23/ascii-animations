"""Christmas Tree 3D: un cerchio dorato si apre a terra, un anello di luce sale e costruisce l'albero, poi si accendono
stella, luci e palline e compaiono i regali. La camera gira attorno all'albero; tutto in tempo reale, fatto di caratteri.

COME AVVIARLO DA TERMINALE (macOS)
Apri il Terminale ed entra nella cartella dove si trova questo file:

    cd ~/Desktop/Progetti            (cambia il percorso con il tuo)

Prima volta (crea l'ambiente virtuale "venv" e installa le librerie):

    python3 -m venv venv
    source venv/bin/activate
    pip install numpy pillow
    python3 christmas_tree.py

Le volte successive basta:

    cd ~/Desktop/Progetti
    source venv/bin/activate
    python3 christmas_tree.py

Quando l'ambiente è attivo vedi (venv) all'inizio della riga del terminale.
Per uscire dall'ambiente virtuale:  deactivate

NELLA FINESTRA
  trascina col mouse = giri tu attorno all'albero   |   Spazio = ferma/riprendi la rotazione
  R = ricomincia da capo   |   Esc = chiude

Tempi (in secondi, in loop):  0-2.5 il cerchio dorato si apre | 1.5-7 l'anello costruisce l'albero | 6.8-8 la stella
                              7.5-10.5 le luci a spirale | 8-10 le palline | 9.5-11 i regali | 20.5-22 dissolvenza

COME FUNZIONA (in breve)
1. È una vera scena 3D. Per ogni cella della finestra parte un "raggio" dalla camera (ray casting): calcoliamo dove
   colpisce per primo i 5 coni dell'albero, il tronco, i regali (scatole) o il pavimento. Sono tutte formule:
   per un cono basta risolvere un'equazione di secondo grado.
2. Nel punto colpito conosciamo la normale (verso dove "guarda" la superficie): più guarda verso la luce, che arriva
   da sinistra, più è chiaro. Per questo il lato destro dell'albero resta in ombra.
3. Luci, palline, stella, neve e stelline sono punti 3D: li proiettiamo sullo schermo e li disegniamo solo se non
   sono nascosti dall'albero (confrontiamo la distanza dalla camera). Così le luci girano davvero dietro l'albero.
4. Infine, come negli altri progetti: la luce sceglie il carattere e il colore tinge il carattere.
"""
import time
import numpy as np

np.seterr(invalid="ignore", divide="ignore")   # i raggi che non colpiscono niente danno "infinito": va bene così

W, H = 150, 76          # colonne e righe di caratteri
FONT_PX = 9             # grandezza del carattere (cambia la dimensione della finestra)
PERIOD = 22.0           # durata del loop in secondi
VIEW_H = 3.35           # altezza visibile della scena, in unità del mondo
CAM_D = 6.0             # distanza della camera dal centro
CAM_EL = 0.30           # quanto la camera guarda dall'alto (radianti)
TARGET_Y = 0.02         # altezza del punto guardato
SPIN = 0.22             # velocità di rotazione della camera (radianti al secondo)
RAMP = np.array(list(" .:-=+*o#%@"))    # caratteri tondi e pieni: l'albero sembra fatto di lucine

LIGHT = (-0.62, 0.55, 0.55)            # direzione verso la luce, rispetto alla camera: da sinistra, dall'alto, davanti
TIERS = [(0.80, -0.74, -0.06), (0.66, -0.40, 0.28), (0.52, -0.06, 0.62), (0.38, 0.28, 0.96), (0.24, 0.62, 1.30)]   # raggio, y base, y punta
Y_GROUND = -1.0
TRUNK_R = 0.13
GOLD = np.array([1.0, 0.78, 0.30])
GIFTS = [  # centro (x, z), metà larghezza, metà altezza, colore, nastro, quando compare
    ((-0.62, 0.50), 0.18, 0.15, (0.86, 0.14, 0.16), (1.00, 0.82, 0.35), 9.5),
    ((0.50, 0.70), 0.13, 0.11, (0.98, 0.76, 0.18), (0.86, 0.14, 0.16), 10.0),
    ((0.85, -0.20), 0.15, 0.13, (0.22, 0.72, 0.30), (1.00, 0.82, 0.35), 10.5),
]

rng = np.random.default_rng(11)
I, J = np.meshgrid(np.arange(W), np.arange(H))
GRAIN = rng.random((H, W))
KY = H / VIEW_H         # celle per unità del mondo in verticale
KX = 2 * KY             # in orizzontale: i caratteri sono larghi la metà di quanto sono alti

# luci a spirale, palline, neve, stelline (posizioni fissate una volta sola)
NL = 420
LK = np.linspace(0, 1, NL)
LY = 1.22 - 1.95 * LK                      # dall'alto verso il basso
LA = 13 * np.pi * LK                       # giri attorno all'albero
ORN = 30
ORN_K = rng.random(ORN)
ORN_Y = 1.15 - 1.85 * ORN_K
ORN_A = rng.random(ORN) * 2 * np.pi
ORN_C = np.array([(0.95, 0.15, 0.18), (1.0, 0.78, 0.25), (0.75, 0.30, 0.95)])[rng.integers(0, 3, ORN)]
SNOW = rng.random((90, 4))
SKY_I, SKY_J = rng.integers(0, W, 110), rng.integers(0, int(H * 0.6), 110)
SKY_PH = rng.random(110) * 6.28


def smooth(a, b, x):
    x = np.clip((np.asarray(x, dtype=float) - a) / (b - a), 0, 1)
    return x * x * (3 - 2 * x)


def unit(v):
    return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-9)


def blur(a, n=1):
    for _ in range(n):
        out = np.zeros_like(a)
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                out += np.roll(np.roll(a, dy, 0), dx, 1)
        a = out / 9
    return a


def hsv(h):
    k = (np.asarray(h)[..., None] * 6 + np.array([0, 4, 2])) % 6
    return np.clip(np.abs(k - 3) - 1, 0, 1)


def tree_radius(y):
    """Raggio dell'albero (il cono più largo) all'altezza y."""
    r = np.zeros_like(np.asarray(y, float))
    for R, y0, y1 in TIERS:
        r = np.maximum(r, np.where((y >= y0) & (y <= y1), R * (y1 - y) / (y1 - y0), 0))
    return r


# ---------------------------------------------------------------- camera
def camera(az):
    """Posizione della camera e i suoi tre assi (destra, su, avanti)."""
    pos = np.array([CAM_D * np.sin(az) * np.cos(CAM_EL), TARGET_Y + CAM_D * np.sin(CAM_EL), -CAM_D * np.cos(az) * np.cos(CAM_EL)])
    fwd = unit(np.array([0.0, TARGET_Y, 0.0]) - pos)
    right = unit(np.cross(np.array([0.0, 1.0, 0.0]), fwd))
    up = np.cross(fwd, right)
    return pos, right, up, fwd


def rays(az):
    pos, right, up, fwd = camera(az)
    sx = (I + 0.5 - W / 2) / KX
    sy = -(J + 0.5 - H / 2) / KY
    d = unit(sx[..., None] * right + sy[..., None] * up + CAM_D * fwd)
    return pos, d


def project(P, az):
    """Punti 3D -> colonna, riga e distanza dalla camera."""
    pos, right, up, fwd = camera(az)
    q = P - pos
    z = q @ fwd
    i = W / 2 + (q @ right) * CAM_D / z * KX - 0.5
    j = H / 2 - (q @ up) * CAM_D / z * KY - 0.5
    return np.rint(i).astype(int), np.rint(j).astype(int), np.linalg.norm(q, axis=-1)


# ---------------------------------------------------------------- intersezioni (ray casting)
def hit_cone(o, d, R, y0, y1):
    """Distanza a cui il raggio colpisce il cono (inf se non lo colpisce) e punto colpito."""
    k2 = (R / (y1 - y0)) ** 2
    oy = o[1] - y1
    a = d[..., 0] ** 2 + d[..., 2] ** 2 - k2 * d[..., 1] ** 2
    b = 2 * (o[0] * d[..., 0] + o[2] * d[..., 2] - k2 * oy * d[..., 1])
    c = o[0] ** 2 + o[2] ** 2 - k2 * oy ** 2
    disc = b * b - 4 * a * c
    sq = np.sqrt(np.clip(disc, 0, None))
    best = np.full(a.shape, np.inf)
    for sgn in (-1, 1):
        t = (-b + sgn * sq) / (2 * a + 1e-12)
        p = o + t[..., None] * d
        th = np.arctan2(p[..., 2], p[..., 0])
        ybot = y0 - 0.07 * (1 + np.sin(9 * th + 3 * R)) - 0.03 * np.sin(23 * th)   # bordo inferiore a festone
        ok = (disc >= 0) & (t > 0) & (p[..., 1] <= y1) & (p[..., 1] >= ybot)
        best = np.where(ok & (t < best), t, best)
    return best


def hit_cylinder(o, d, r, y0, y1):
    a = d[..., 0] ** 2 + d[..., 2] ** 2
    b = 2 * (o[0] * d[..., 0] + o[2] * d[..., 2])
    c = o[0] ** 2 + o[2] ** 2 - r * r
    disc = b * b - 4 * a * c
    t = (-b - np.sqrt(np.clip(disc, 0, None))) / (2 * a + 1e-12)
    y = o[1] + t * d[..., 1]
    return np.where((disc >= 0) & (t > 0) & (y >= y0) & (y <= y1), t, np.inf)


def hit_box(o, d, lo, hi):
    inv = 1 / np.where(np.abs(d) < 1e-9, 1e-9, d)
    t1, t2 = (lo - o) * inv, (hi - o) * inv
    tmin = np.minimum(t1, t2).max(-1)
    tmax = np.maximum(t1, t2).min(-1)
    return np.where((tmax >= tmin) & (tmin > 0), tmin, np.inf)


# ---------------------------------------------------------------- la scena
def scene(t, az):
    t_loop = t % PERIOD
    fade = float(1 - smooth(PERIOD - 1.5, PERIOD, t_loop))
    t = t_loop
    o, d = rays(az)
    pos = o
    _, right, up, fwd = camera(az)
    Lw = unit(LIGHT[0] * right + LIGHT[1] * up - LIGHT[2] * fwd)   # la luce gira con la camera: sempre da sinistra
    depth = np.full((H, W), np.inf)
    B = np.zeros((H, W))
    C = np.zeros((H, W, 3))

    def shade(n, base, spec=0.15, amb=0.16):
        view = -d
        ndl = np.clip((n * Lw).sum(-1), 0, 1)
        h = unit(Lw + view)
        sp = np.clip((n * h).sum(-1), 0, 1) ** 24 * spec
        col = base * (amb + 0.95 * ndl)[..., None] + sp[..., None]
        return col

    def put(tt, col):
        nonlocal depth, B, C
        m = tt < depth
        lum = col @ np.array([0.30, 0.59, 0.11])
        B = np.where(m, np.clip(lum * 2.1, 0, 1), B)
        C = np.where(m[..., None], col / np.maximum(col.max(-1, keepdims=True), 0.35), C)
        depth = np.where(m, tt, depth)

    # --- pavimento: cerchio dorato in prospettiva che si apre dal centro e ruota piano
    tg = (Y_GROUND - o[1]) / np.where(np.abs(d[..., 1]) < 1e-9, -1e-9, d[..., 1])
    gp = o + tg[..., None] * d
    gr = np.hypot(gp[..., 0], gp[..., 2])
    ga = np.arctan2(gp[..., 2], gp[..., 0])
    open_r = 1.9 * float(smooth(0.0, 2.5, t))
    g = np.zeros((H, W))
    for k, rr in enumerate((0.45, 0.82, 1.15, 1.48, 1.72)):
        ring = np.exp(-((gr - rr) / 0.022) ** 2)
        dash = smooth(-0.2, 0.4, np.sin(ga * (10 + 4 * k) + t * (0.6 if k % 2 else -0.6)))
        g = np.maximum(g, ring * (0.35 + 0.65 * dash))
    ticks = (np.abs(((ga * 30 / np.pi) % 1) - 0.5) > 0.40) & (gr > 1.50) & (gr < 1.68)     # tacche come un orologio
    g = np.maximum(g, ticks * 0.7)
    star12 = np.abs(np.cos(6 * (ga + 0.05 * t))) ** 40 * (gr > 0.5) * (gr < 1.1)            # raggi della rosa
    g = np.maximum(g, star12 * 0.6)
    g = g * (gr < open_r) * (tg > 0)
    gcol = np.broadcast_to(GOLD, (H, W, 3)) * (0.25 + 0.85 * g)[..., None]
    gm = (g > 0.15) & (tg > 0)
    B = np.where(gm, 0.20 + 0.60 * g, B)
    C = np.where(gm[..., None], gcol / np.maximum(gcol.max(-1, keepdims=True), 0.35), C)
    depth = np.where(tg > 0, tg, depth)

    # --- l'albero: nasce dal basso, fin dove è arrivato l'anello di luce
    y_cut = Y_GROUND + (TIERS[-1][2] + 0.05 - Y_GROUND) * float(smooth(1.5, 7.0, t))
    tt_trunk = hit_cylinder(o, d, TRUNK_R, Y_GROUND, TIERS[0][1] + 0.05)
    pt = o + tt_trunk[..., None] * d
    tt_trunk = np.where(pt[..., 1] <= y_cut, tt_trunk, np.inf)
    nt = unit(np.stack([pt[..., 0], np.zeros((H, W)), pt[..., 2]], -1))
    bark = 0.8 + 0.3 * np.sin(40 * pt[..., 1] + 9 * np.arctan2(pt[..., 2], pt[..., 0]))
    put(tt_trunk, shade(nt, np.array([0.42, 0.24, 0.12]) * bark[..., None]))
    for idx, (R, y0, y1) in enumerate(TIERS):
        tt = hit_cone(o, d, R, y0, y1)
        p = o + np.where(np.isinf(tt), 0, tt)[..., None] * d
        tt = np.where(p[..., 1] <= y_cut, tt, np.inf)
        k2 = (R / (y1 - y0)) ** 2
        n = unit(np.stack([p[..., 0], k2 * (y1 - p[..., 1]), p[..., 2]], -1))
        th = np.arctan2(p[..., 2], p[..., 0])
        h = (p[..., 1] - y0) / (y1 - y0)                                  # 0 alla base del piano, 1 in punta
        needles = 0.65 + 0.35 * np.sin(31 * th + 47 * p[..., 1]) * np.sin(17 * th - 29 * p[..., 1] + idx)
        base = np.array([0.16, 0.50, 0.18]) + np.array([0.30, 0.38, 0.14]) * np.clip(h, 0, 1)[..., None]
        shadow = np.ones((H, W))
        if idx + 1 < len(TIERS):                                       # ombra appena sotto il piano di sopra
            ya = TIERS[idx + 1][1]
            shadow = 0.18 + 0.82 * smooth(ya - 0.04, ya - 0.20, p[..., 1])
        rim = 1 + 0.55 * smooth(0.22, 0.0, h)                          # il bordo del piano prende più luce
        base = base * (shadow * rim)[..., None] * needles[..., None]
        put(tt, shade(n, base, spec=0.10))

    # --- i regali: scatole che "saltano" fuori
    for (cx, cz), hw, hh, col, rib, tg0 in GIFTS:
        s = float(smooth(tg0, tg0 + 0.5, t))
        if s <= 0:
            continue
        pop = s * (1 + 0.25 * np.sin(np.pi * s))
        lo = np.array([cx - hw * pop, Y_GROUND, cz - hw * pop])
        hi = np.array([cx + hw * pop, Y_GROUND + 2 * hh * pop, cz + hw * pop])
        tt = hit_box(o, d, lo, hi)
        p = o + np.where(np.isinf(tt), 0, tt)[..., None] * d
        c = (lo + hi) / 2
        q = (p - c) / ((hi - lo) / 2)
        face = np.argmax(np.abs(q), -1)
        n = np.zeros((H, W, 3))
        for ax in range(3):
            n[..., ax] = np.where(face == ax, np.sign(q[..., ax]), 0)
        ribbon = (np.abs(q[..., 0]) < 0.16) | (np.abs(q[..., 2]) < 0.16)
        base = np.where(ribbon[..., None], np.array(rib), np.array(col))
        put(tt, shade(n, base, spec=0.3, amb=0.30))

    # --- punti luminosi (non illuminati): luci, palline, anello, stella, neve
    pts, cols, bri = [], [], []
    if 1.3 < t < 7.6:                                                  # l'anello che costruisce l'albero
        wv = float(smooth(1.3, 1.8, t)) * (1 - float(smooth(7.0, 7.6, t)))
        rr = tree_radius(np.array([y_cut]))[0] + 0.14
        a = np.linspace(0, 2 * np.pi, 220, endpoint=False) + t * 2.5
        for dy, bb in ((0.0, 1.0), (0.035, 0.6), (-0.035, 0.6)):
            pts.append(np.stack([rr * np.cos(a), np.full(220, y_cut + dy), rr * np.sin(a)], 1))
            cols.append(np.tile([1.0, 0.95, 0.80], (220, 1)))
            bri.append(np.full(220, bb * wv))
    lit = float(smooth(7.5, 10.5, t))                                  # luci a spirale, dall'alto verso il basso
    lv = LK < lit
    if lv.any():
        rad = tree_radius(LY[lv]) + 0.035
        lc = hsv((LK[lv] * 5 + 0.10 * t) % 1.0) * 0.75 + 0.25
        lb = 0.70 + 0.30 * np.sin(t * 4.0 + LK[lv] * 90)
        for da in (0.0, 0.035, -0.035):                                # ogni luce è un po' più grande di un punto
            pts.append(np.stack([rad * np.cos(LA[lv] + da), LY[lv], rad * np.sin(LA[lv] + da)], 1))
            cols.append(lc)
            bri.append(lb * (1.0 if da == 0 else 0.8))
    ov = ORN_K < float(smooth(8.0, 10.0, t)) * 1.0
    if ov.any():
        rr = tree_radius(ORN_Y[ov]) * 0.97 + 0.03
        c0 = np.stack([rr * np.cos(ORN_A[ov]), ORN_Y[ov], rr * np.sin(ORN_A[ov])], 1)
        for off in ((0, 0, 0), (0.03, 0, 0), (-0.03, 0, 0), (0, 0.035, 0), (0, -0.035, 0)):
            pts.append(c0 + np.array(off))
            cols.append(ORN_C[ov])
            bri.append(np.full(int(ov.sum()), 0.85))
    sx, sy, sz, ph = SNOW.T                                            # neve
    sp = np.stack([(sx - 0.5) * 5.0 + 0.15 * np.sin(t + ph * 6), 2.2 - ((sy * 3.6 + t * (0.20 + 0.15 * ph)) % 3.6),
                   (sz - 0.5) * 4.0], 1)
    pts.append(sp)
    cols.append(np.tile([0.85, 0.90, 1.0], (len(sp), 1)))
    bri.append(0.18 + 0.25 * ph)
    if pts:
        P, Cp, Bp = np.concatenate(pts), np.concatenate(cols), np.concatenate(bri)
        ii, jj, dist = project(P, az)
        ok = (ii >= 0) & (ii < W) & (jj >= 0) & (jj < H)
        ii, jj, dist, Cp, Bp = ii[ok], jj[ok], dist[ok], Cp[ok], Bp[ok]
        vis = dist < depth[jj, ii] + 0.02                              # nascosti se l'albero è davanti
        ii, jj, Cp, Bp = ii[vis], jj[vis], Cp[vis], Bp[vis]
        order = np.argsort(Bp)
        B[jj[order], ii[order]] = np.maximum(B[jj[order], ii[order]], Bp[order])
        C[jj[order], ii[order]] = Cp[order]

    # --- la stella in cima, sempre rivolta verso di noi, con il bagliore a croce
    st = float(smooth(6.8, 8.0, t))
    if st > 0:
        si, sj, _ = project(np.array([[0.0, TIERS[-1][2] + 0.07, 0.0]]), az)
        si, sj = int(si[0]), int(sj[0])
        pul = (0.75 + 0.25 * np.sin(t * 2.4)) * st
        dI, dJ = (I - si) / 2.0, (J - sj) * 1.0
        r = np.hypot(dI, dJ) + 1e-6
        ang = np.arctan2(dJ, dI)
        star_shape = r < (2.6 + 1.6 * np.cos(5 * ang + np.pi / 2)) * st      # stella a 5 punte
        rays_ = (np.exp(-np.abs(dJ) * 2.5) * np.exp(-np.abs(dI) / 3.5) + np.exp(-np.abs(dI) * 2.5) * np.exp(-np.abs(dJ) / 3.5)) * pul
        sb = np.maximum(star_shape * 0.98 * st, rays_)
        m = sb > B
        B = np.where(m, sb, B)
        C = np.where(m[..., None], np.array([1.0, 0.88, 0.45]), C)

    # --- cielo: stelline che brillano, un leggero alone attorno a ciò che è luminoso
    glow = blur(C * B[..., None], 2) * 0.55
    gl = glow @ np.array([0.30, 0.59, 0.11])
    empty = B < 0.05
    sky = np.zeros((H, W))
    sky[SKY_J, SKY_I] = 0.08 + 0.10 * (0.5 + 0.5 * np.sin(t * 1.6 + SKY_PH))
    B = np.where(empty, np.clip(np.where(gl > 0.06, gl, 0) + sky, 0, 1), B)
    C = np.where(empty[..., None], np.clip(glow / np.maximum(gl[..., None], 1e-3) * 0.8, 0, 1) * (gl[..., None] > sky[..., None])
                 + np.array([0.85, 0.88, 1.0]) * (gl[..., None] <= sky[..., None]), C)
    return np.clip(B * fade, 0, 1), np.clip(C, 0, 1)


# ---------------------------------------------------------------- rendering
def load_font(px):
    from PIL import ImageFont
    for p in ("/System/Library/Fonts/Menlo.ttc", "/System/Library/Fonts/Monaco.ttf",
              "/Library/Fonts/Courier New.ttf", "C:/Windows/Fonts/consola.ttf",
              "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"):
        try:
            return ImageFont.truetype(p, px)
        except OSError:
            pass
    return ImageFont.load_default()


def build_atlas():
    from PIL import Image, ImageDraw
    font = load_font(FONT_PX)
    gw = max(4, round(font.getlength("M")))
    gh = 2 * gw
    atlas = np.zeros((len(RAMP), gh, gw), np.float32)
    for n, ch in enumerate(RAMP):
        im = Image.new("L", (gw, gh), 0)
        ImageDraw.Draw(im).text((0, 1), ch, font=font, fill=255)
        atlas[n] = np.asarray(im, np.float32) / 255
    return np.clip(atlas * 1.35, 0, 1), gw, gh


def render(t, az, atlas, gw, gh):
    B, C = scene(t, az)
    idx = np.rint(np.clip(B + (GRAIN - 0.5) * 0.04 * (B > 0.02), 0, 1) * (len(RAMP) - 1)).astype(int)
    img = atlas[idx][..., None] * C[:, :, None, None, :]              # (H, W, gh, gw, 3)
    img = img.transpose(0, 2, 1, 3, 4).reshape(H * gh, W * gw, 3)
    return (np.clip(img, 0, 1) * 255).astype(np.uint8)


# ---------------------------------------------------------------- finestra
def main():
    import tkinter as tk
    from PIL import Image, ImageTk
    atlas, gw, gh = build_atlas()
    st = {"t0": time.perf_counter(), "az": 0.0, "spin": True, "drag": None, "last": time.perf_counter()}
    root = tk.Tk()
    root.title("Christmas Tree")
    root.configure(bg="black")
    root.resizable(False, False)
    root.bind("<Escape>", lambda e: root.destroy())
    root.bind("<Key-r>", lambda e: st.update(t0=time.perf_counter()))
    root.bind("<space>", lambda e: st.update(spin=not st["spin"]))
    photo = ImageTk.PhotoImage(Image.fromarray(render(0, 0.0, atlas, gw, gh)))
    label = tk.Label(root, image=photo, bd=0, highlightthickness=0, bg="black", cursor="hand2")
    label.pack()
    label.bind("<ButtonPress-1>", lambda e: st.update(drag=(e.x, st["az"])))
    label.bind("<ButtonRelease-1>", lambda e: st.update(drag=None))

    def drag(e):
        if st["drag"]:
            x0, a0 = st["drag"]
            st["az"] = a0 - (e.x - x0) * 0.01
    label.bind("<B1-Motion>", drag)

    def step():
        s = time.perf_counter()
        if st["spin"] and not st["drag"]:
            st["az"] += SPIN * (s - st["last"])                       # la camera gira attorno all'albero
        st["last"] = s
        photo.paste(Image.fromarray(render(s - st["t0"], st["az"], atlas, gw, gh)))
        root.after(max(1, 40 - int((time.perf_counter() - s) * 1000)), step)

    step()
    root.mainloop()


if __name__ == "__main__":
    main()
