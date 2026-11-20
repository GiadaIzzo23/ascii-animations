"""Lillies: un gambo cresce dal basso, nasce un bocciolo rosa/bianco e si schiude un giglio rosa/arancione.

Tempi (in secondi, in loop):  0-6 gambo e foglie | 5-9 bocciolo | 9-13 il bocciolo si gonfia
                              13-19 il giglio si schiude | 19-22 dissolvenza e si ricomincia
"""
import time
import numpy as np

W, H = 100, 54          # colonne e righe di caratteri
FONT_PX = 11            # grandezza del carattere (più piccolo = più dettaglio)
PERIOD = 22.0           # durata del loop in secondi
RAMP = np.array(list(" .'`^\",:;Il!i><~+_-?][}{1)(|\\/tfjrxnuvczXYUJCLQ0OZmwqpdbkhao*#MW&8%B@$"))

rng = np.random.default_rng(3)
I, J = np.meshgrid(np.arange(W), np.arange(H))
U = (I - W / 2 + .5) * 0.5 / (H / 2)      # un carattere è alto circa il doppio di quanto è largo
V = (J - H / 2 + .5) / (H / 2)            # V cresce verso il basso
GRAIN = rng.random((H, W))
POLLEN = rng.random(22)
TILT = np.radians(32)                     # il fiore è visto leggermente dall'alto
CY = -0.28                                # altezza della testa del fiore
LEAVES = [(0.88, -1, 50, 0.50), (0.74, 1, 54, 0.50), (0.55, -1, 44, 0.46),
          (0.40, 1, 42, 0.42), (0.22, -1, 36, 0.36), (0.08, 1, 33, 0.30)]   # base, lato, angolo, lunghezza


def smooth(a, b, x):
    x = np.clip((np.asarray(x, dtype=float) - a) / (b - a), 0, 1)
    return x * x * (3 - 2 * x)


def grad(s, stops):
    """Gradiente di colore: stops = [(posizione, (r, g, b)), ...] valutato su s."""
    xs = [p for p, _ in stops]
    cs = np.array([c for _, c in stops], float)
    return np.stack([np.interp(s, xs, cs[:, i]) for i in range(3)], -1)


def cum(a, length):
    return np.concatenate([[0], np.cumsum((a[1:] + a[:-1]) / 2)]) * length / (len(a) - 1)


def sweep(pts, rad):
    """Disegna un tratto spesso lungo una curva. Restituisce maschera, posizione lungo il tratto e lato (-1..1)."""
    n = len(pts)
    dx = U[None] - pts[:, 0, None, None]
    dy = V[None] - pts[:, 1, None, None]
    nd = np.hypot(dx, dy) / rad[:, None, None]
    k = nd.argmin(0)
    best = np.take_along_axis(nd, k[None], 0)[0]
    tang = np.gradient(pts, axis=0)
    tang /= np.maximum(np.linalg.norm(tang, axis=1, keepdims=True), 1e-9)
    lat = ((U - pts[k, 0]) * (-tang[k, 1]) + (V - pts[k, 1]) * tang[k, 0]) / rad[k]
    return best < 1, k / (n - 1), lat


class Layer:
    def __init__(self):
        self.B = np.zeros((H, W))
        self.C = np.zeros((H, W, 3))

    def put(self, mask, b, col):
        self.B = np.where(mask, b, self.B)
        self.C = np.where(mask[..., None], col, self.C)


# ---------------------------------------------------------------- foglie e gambo
def xs(v, t):
    return 0.07 * np.sin(2.6 * v + 0.4) + 0.02 * np.sin(t * 0.9) * (1 - v) * 0.5


def draw_leaves(lay, t, tip):
    for vb, side, ang, ll in LEAVES:
        g = float(smooth(0, 1, (vb - tip) / 0.6))
        if g < 0.03:
            continue
        L, n = ll * g, 18
        s = np.linspace(0, 1, n)
        a = np.radians(ang) + np.radians(40) * s ** 2                 # la foglia si arcua verso l'esterno
        x = xs(vb, t) + cum(side * np.sin(a), L)
        y = vb + cum(-np.cos(a), L)
        rad = np.maximum(0.10 * L * np.sin(np.pi * s ** 0.7) ** 0.9, 0.006)
        mask, sp, lat = sweep(np.stack([x, y], 1), rad)
        col = grad(sp, [(0, (.25, .65, .22)), (1, (.42, .86, .36))])
        mid = np.abs(lat) < 0.12
        b = np.where(mid, 0.78, 0.42 + 0.22 * (1 - np.clip(lat, -1, 1) ** 2))
        col = np.where(mid[..., None], (.62, .96, .52), col)
        lay.put(mask, b, col)


def draw_stem(lay, t, tip):
    sx = xs(V, t)
    rad = 0.020 + 0.012 * smooth(-0.3, 1.0, V)
    lat = (U - sx) / rad
    stem = (np.abs(lat) < 1) & (V >= tip) & (V <= 1.2)
    tip_disk = np.hypot(U - xs(tip, t), V - tip) < 0.02
    young = smooth(0.0, 0.35, V - tip)[..., None]
    col = np.array([.65, .97, .45]) * (1 - young) + np.array([.30, .75, .28]) * young
    b = 0.50 + 0.22 * (1 - np.clip(lat, -1, 1) ** 2) + 0.06 * np.sin(V * 50)
    lay.put(stem | tip_disk, b, col)


# ---------------------------------------------------------------- fiore
def to_screen(cx, cy, px, py, pz):
    return np.stack([cx + px, cy - pz * np.cos(TILT) + py * np.sin(TILT)], 1)


def make_petal(i, cx, cy, L, th0, bend, o):
    n = 26
    s = np.linspace(0, 1, n)
    outer = i % 2 == 0
    th = th0 + np.radians(5 if outer else -5) + bend * s ** 2
    phi = i * np.pi / 3 + np.radians(12 * o)
    d = (np.sin(th) * np.cos(phi), np.sin(th) * np.sin(phi), np.cos(th))
    px, py, pz = (cum(a, L) for a in d)
    wmax = (0.26 - 0.10 * o) * L * (1.0 if outer else 1.15)
    rad = np.maximum(wmax * np.sin(np.pi * s ** 0.8) ** 0.85, 0.006)
    return to_screen(cx, cy, px, py, pz), rad, py.mean()


def paint_petal(lay, pts, rad, i, ob, shade):
    mask, s, lat = sweep(pts, rad)
    bloom = grad(s, [(0, (1.0, .58, .12)), (.25, (1.0, .52, .30)), (.5, (1.0, .45, .48)), (1, (1.0, .58, .78))])
    bud = grad(s, [(0, (.72, .95, .65)), (.2, (.98, .96, .90)), (.6, (1.0, .80, .90)), (1, (1.0, .55, .78))])
    col = bud * (1 - ob) + bloom * ob
    b = (0.62 + 0.28 * (1 - np.clip(lat, -1, 1) ** 2)) * shade
    mid = np.abs(lat) < 0.10
    b = np.where(mid, b * 0.7, b)
    col = np.where(mid[..., None], col * np.array([1, .8, .85]), col)
    if ob > 0.5:                                                      # puntini scuri tipici dei gigli
        spots = (np.sin(s * 55 + i * 2.0) * np.sin(lat * 11 + i) > 0.78) & (s > 0.1) & (s < 0.6)
        b = np.where(spots, b * 0.6, b)
        col = np.where(spots[..., None], np.array([.85, .2, .4]), col)
    lay.put(mask, b, col)


def draw_stamens(lay, cx, cy, L, o):
    if o < 0.25:
        return
    g = float(smooth(0.25, 0.9, o))
    for i in range(7):                                                # 6 stami + il pistillo al centro
        pistil = i == 6
        phi = i * np.pi / 3 + np.radians(30)
        n = 14
        s = np.linspace(0, 1, n)
        th = np.radians(6 if pistil else 14) + np.radians(10 if pistil else 24) * s ** 1.5
        d = (np.sin(th) * np.cos(phi), np.sin(th) * np.sin(phi), np.cos(th))
        length = (1.0 if pistil else 0.85) * L * g
        pts = to_screen(cx, cy, *(cum(a, length) for a in d))
        mask, _, _ = sweep(pts, np.full(n, 0.012))
        lay.put(mask, 0.55, np.array([.95, .80, .50]))
        tip = np.hypot(U - pts[-1, 0], V - pts[-1, 1]) < (0.03 if pistil else 0.04) * g
        lay.put(tip, 0.85, np.array([1.0, .55, .70]) if pistil else np.array([.85, .33, .10]))


def draw_flower(lay, t, cx):
    if t < 5.0:
        return
    Lb = 0.04 + 0.30 * smooth(5, 9, t) + 0.04 * smooth(9, 13, t)
    o = float(smooth(13, 19, t))
    L = Lb + 0.17 * o
    th0 = np.radians(18 + 20 * o)
    bend = np.radians(-22 + 86 * o)               # bocciolo a bulbo, poi petali che si ripiegano indietro
    ob = float(smooth(0.05, 0.85, o))
    petals = sorted((make_petal(i, cx, CY, L, th0, bend, o) + (i,) for i in range(6)), key=lambda p: p[2])
    for pts, rad, depth, i in petals:
        if depth <= 0:
            paint_petal(lay, pts, rad, i, ob, 0.8)
    draw_stamens(lay, cx, CY, L, o)
    for pts, rad, depth, i in petals:
        if depth > 0:
            paint_petal(lay, pts, rad, i, ob, 1.05)


def draw_extras(lay, t, cx, fade):
    if t > 14.5:                                                      # polline che sale
        wp = float(smooth(14.5, 17, t)) * fade
        for ph in POLLEN:
            age = (t * 0.1 + ph) % 1.0
            x = cx + 0.55 * np.sin(ph * 37 + t * 0.6) * (0.2 + age)
            y = CY + 0.05 - age * 0.7
            i, j = int(round(x * (H / 2) / 0.5 + W / 2 - 0.5)), int(round(y * (H / 2) + H / 2 - 0.5))
            b = wp * np.sin(np.pi * age) * 0.6
            if 0 <= i < W and 0 <= j < H and b > lay.B[j, i]:
                lay.B[j, i], lay.C[j, i] = b, (1.0, .85, .45)


# ---------------------------------------------------------------- timeline
def scene(t):
    t %= PERIOD
    fade = float(1 - smooth(20.5, 22, t))
    cx = float(xs(CY, t))
    tip = 1.05 + (CY - 1.05) * float(smooth(0.3, 6.0, t))             # il gambo sale dal basso
    lay = Layer()
    draw_extras(lay, t, cx, fade)
    draw_leaves(lay, t, tip)
    draw_stem(lay, t, tip)
    draw_flower(lay, t, cx)
    B = lay.B * fade
    C = lay.C * (0.70 + 0.30 * np.clip(B * 1.3, 0, 1))[..., None]
    return B, C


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


def render(t, atlas, gw, gh):
    B, C = scene(t)
    idx = np.rint(np.clip(B + (GRAIN - 0.5) * 0.04 * (B > 0.02), 0, 1) * (len(RAMP) - 1)).astype(int)
    img = atlas[idx][..., None] * C[:, :, None, None, :]              # (H, W, gh, gw, 3)
    img = img.transpose(0, 2, 1, 3, 4).reshape(H * gh, W * gw, 3)
    return (np.clip(img, 0, 1) * 255).astype(np.uint8)


# ---------------------------------------------------------------- finestra
def main():
    import tkinter as tk
    from PIL import Image, ImageTk
    atlas, gw, gh = build_atlas()
    root = tk.Tk()
    root.title("Lillies")
    root.configure(bg="black")
    root.resizable(False, False)
    root.bind("<Escape>", lambda e: root.destroy())
    photo = ImageTk.PhotoImage(Image.fromarray(render(0, atlas, gw, gh)))
    label = tk.Label(root, image=photo, bd=0, highlightthickness=0, bg="black")
    label.pack()
    t0 = time.perf_counter()

    def step():
        s = time.perf_counter()
        photo.paste(Image.fromarray(render(s - t0, atlas, gw, gh)))
        root.after(max(1, 40 - int((time.perf_counter() - s) * 1000)), step)

    step()
    root.mainloop()


if __name__ == "__main__":
    main()