import time
import numpy as np

W, H = 110, 60          # colonne e righe di caratteri
FONT_PX = 11            # grandezza del carattere (più piccolo = più dettaglio)
PERIOD = 16.0           # durata del loop in secondi
RAMP = np.array(list(" .'`^\",:;Il!i><~+_-?][}{1)(|\\/tfjrxnuvczXYUJCLQ0OZmwqpdbkhao*#MW&8%B@$"))

rng = np.random.default_rng(11)
I, J = np.meshgrid(np.arange(W), np.arange(H))
U = (I - W / 2 + .5) * 0.5 / (H / 2)      # un carattere è alto circa il doppio di quanto è largo
V = (J - H / 2 + .5) / (H / 2)            # V cresce verso il basso
GRAIN = rng.random((H, W))

GC = 0.60                                 # altezza del centro del cerchio dorato
RINGS = [0.88, 0.72, 0.56, 0.40]          # raggi degli anelli del cerchio
TIERS = [(-0.74, -0.38, 0.20), (-0.54, -0.10, 0.31),
         (-0.30, 0.16, 0.42), (-0.04, 0.42, 0.52)]   # piani dell'albero: alto, basso, semi-larghezza massima
STAR_Y = -0.80                            # altezza della stella in cima
GOLD = np.array([1.0, 0.78, 0.32])
GAR_COL = [(1, .30, .40), (1, .82, .30), (.40, .85, 1), (.85, .50, 1), (.50, 1, .60)]
ORN_COL = [(1, .20, .25), (1, .75, .25), (.50, .70, 1)]


def smooth(a, b, x):
    x = np.clip((np.asarray(x, dtype=float) - a) / (b - a), 0, 1)
    return x * x * (3 - 2 * x)


def hw(v):
    """Semi-larghezza dell'albero all'altezza v (0 fuori dall'albero)."""
    best = 0.0
    for yt, yb, wm in TIERS:
        if yt <= v <= yb:
            best = max(best, wm * ((v - yt) / (yb - yt)) ** 0.85)
    return best


# ---------------------------------------------------------------- albero (calcolato una volta sola)
def build_tree():
    B = np.zeros((H, W))
    C = np.zeros((H, W, 3))
    M = np.zeros((H, W), bool)
    nz = 0.5 + 0.25 * np.sin(U * 57 + V * 23) * np.sin(V * 71 - U * 13) + 0.25 * np.sin(U * 113 - V * 47)
    dark, light = np.array([.16, .55, .18]), np.array([.62, .95, .40])
    trunk = (np.abs(U) < 0.05) & (V > 0.36) & (V < 0.56)
    B[trunk] = 0.42
    C[trunk] = (.55, .32, .15)
    M |= trunk
    for k in range(len(TIERS) - 1, -1, -1):                           # dal piano più basso: quelli in alto stanno davanti
        yt, yb, wm = TIERS[k]
        frac = (V - yt) / (yb - yt)
        w = wm * np.clip(frac, 0, 1) ** 0.85 + 0.012 * np.sin(V * 70 + k)
        skirt = 0.050 * np.abs(np.sin(U * 26 + k * 1.7))             # bordo inferiore a festone
        m = (frac >= 0) & (V <= yb + skirt) & (np.abs(U) <= w)
        b = 0.86 - 0.46 * smooth(0.60, 1.0, frac) - 0.16 * np.clip(U / np.maximum(w, 0.02), -1, 1)
        b = np.clip(b * (0.70 + 0.45 * nz) + (GRAIN - 0.5) * 0.10, 0.12, 1)
        col = dark + (light - dark) * b[..., None]
        B = np.where(m, b, B)
        C = np.where(m[..., None], col, C)
        M |= m
    return B, C, M


TB, TC, TM = build_tree()
_cand = np.argwhere(TM & (V < 0.36))
ORNAMENTS = [(int(j), int(i), rng.random() * 6.28, ORN_COL[k % 3])
             for k, (j, i) in enumerate(_cand[rng.choice(len(_cand), 38, replace=False)])]

NSTARS = 90                                                            # stelline del cielo
STAR_I, STAR_J = rng.integers(0, W, NSTARS), rng.integers(0, H, NSTARS)
STAR_PH, STAR_B = rng.random(NSTARS) * 6.28, 0.025 + rng.random(NSTARS) * 0.03   # luminosità bassa = caratteri piccoli come . ' `


# ---------------------------------------------------------------- elementi della scena
def ellipse_d(a, cy, flat):
    """Distanza (in unità della scena) da un'ellisse di semiasse a, e angolo lungo l'ellisse."""
    ry = a * flat
    e = np.hypot(U / a, (V - cy) / ry) + 1e-9
    gx, gy = U / (a * a) / e, (V - cy) / (ry * ry) / e
    d = np.abs(e - 1) / np.maximum(np.hypot(gx, gy), 1e-9)
    return d, np.arctan2((V - cy) / ry, U / a)


def ground(t):
    """Cerchio dorato a terra: anelli concentrici tratteggiati che ruotano piano."""
    B = np.zeros((H, W))
    for k, a in enumerate(RINGS):
        d, ang = ellipse_d(a, GC, 0.27)
        alpha = 1 - smooth(0.010, 0.030, d)
        dash = smooth(-0.3, 0.3, np.sin(ang * (9 + 3 * k) + t * (0.7 if k % 2 else -0.7)))
        B = np.maximum(B, alpha * (0.22 + 0.38 * dash))
    return B * float(smooth(0, 1.5, t))


def scan_ring(t, ry):
    """L'anello di luce che sale e costruisce l'albero."""
    a = max(hw(ry + 0.10), 0.07) + 0.13
    d, _ = ellipse_d(a, ry, 0.26)
    b = np.clip((1 - smooth(0.012, 0.034, d)) + 0.35 * np.exp(-(d / 0.05) ** 2) + 0.5 * ((GRAIN > 0.88) & (d < 0.07)), 0, 1)
    return b * float(smooth(1.0, 1.6, t)) * float(1 - smooth(7.0, 8.0, t))


def star(t):
    dd = np.hypot(U, V - STAR_Y)
    core = np.exp(-(dd / 0.05) ** 2)
    vray = np.exp(-(np.abs(U) / 0.014) ** 2) * np.exp(-np.abs(V - STAR_Y) / 0.16)
    hray = np.exp(-(np.abs(V - STAR_Y) / 0.022) ** 2) * np.exp(-np.abs(U) / 0.13)
    return np.clip(core + 0.8 * (vray + hray), 0, 1) * float(smooth(6.8, 7.8, t)) * (0.8 + 0.2 * np.sin(t * 4))


def put_cell(B, C, x, y, b, col):
    i, j = int(round(x * (H / 2) / 0.5 + W / 2 - 0.5)), int(round(y * (H / 2) + H / 2 - 0.5))
    if 0 <= i < W and 0 <= j < H and b > B[j, i]:
        B[j, i], C[j, i] = b, col


def garlands(B, C, t, vis):
    """Tre ghirlande a spirale: le luci si accendono dalla cima verso il basso."""
    lit = float(smooth(8.0, 11.0, t))
    for g in range(3):
        for k in range(70):
            s = k / 69
            if lit <= 0 or s > lit:
                break
            y = -0.68 + s * 1.05
            ang = s * 5.5 * 2 * np.pi + g * 2 * np.pi / 3 + t * 0.4
            x = hw(y) * 0.92 * np.sin(ang)
            tw = 0.65 + 0.35 * np.sin(t * 3 + k * 1.7 + g)
            b, col = (0.95 if np.cos(ang) > 0 else 0.30) * tw, GAR_COL[(k + g) % 5]
            put_cell(B, C, x, y, b, col)
            put_cell(B, C, x - 0.0167, y, 0.65 * b, col)                  # ogni luce è larga 3 celle: si vede meglio
            put_cell(B, C, x + 0.0167, y, 0.65 * b, col)


def gifts(B, C, t):
    """Due regali ai piedi dell'albero."""
    g = float(smooth(8.4, 9.4, t))
    if g < 0.02:
        return
    for (x0, x1, y0, y1, box, rib) in [(0.14, 0.30, 0.56, 0.72, (.85, .15, .20), (1, .80, .30)),
                                       (-0.34, -0.22, 0.62, 0.72, (1, .75, .30), (.85, .15, .20))]:
        m = (U >= x0) & (U <= x1) & (V >= y0) & (V <= y1)
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        r = m & ((np.abs(U - cx) < 0.018) | (np.abs(V - cy) < 0.022))
        halo = (U >= x0 - 0.03) & (U <= x1 + 0.03) & (V >= y0 - 0.04) & (V <= y1 + 0.03)
        B[halo] = 0.0                                                      # spazio libero attorno al regalo
        B[m] = 0.80 * g
        C[m] = box
        B[r] = 1.0 * g
        C[r] = rib


# ---------------------------------------------------------------- timeline
def scene(t):
    t %= PERIOD
    fade = float(1 - smooth(14.6, 16.0, t))
    SB = np.zeros((H, W))                                              # cielo stellato (non sparisce mai)
    SC = np.zeros((H, W, 3))
    SB[STAR_J, STAR_I] = STAR_B * (0.70 + 0.30 * np.sin(t * 1.6 + STAR_PH))
    SC[STAR_J, STAR_I] = (1.0, 1.0, 1.0)

    g = ground(t)
    B = np.where(g > 0.02, g, 0.0)
    C = np.zeros((H, W, 3)) + GOLD * (g > 0.02)[..., None]

    prog = float(smooth(1.2, 7.2, t))
    ry = 0.62 + (-0.90 - 0.62) * prog                                  # l'anello sale: sotto di lui l'albero è visibile
    vis = TM & (V >= ry)
    B = np.where(vis, TB, B)
    C = np.where(vis[..., None], TC, C)
    near = np.exp(-((V - ry) / 0.06) ** 2) * TM * (1 - float(smooth(7.0, 8.0, t))) * float(prog > 0)
    B = np.clip(B + 0.35 * near, 0, 1)
    C = C * (1 - 0.6 * near[..., None]) + np.array([1.0, .85, .95]) * 0.6 * near[..., None]

    for cj, ci, ph, col in ORNAMENTS:                                  # palline
        if vis[cj, ci]:
            B[cj, ci], C[cj, ci] = 0.70 + 0.30 * np.sin(t * 2.2 + ph), col
    gifts(B, C, t)
    garlands(B, C, t, vis)

    if 1.0 < t < 8.0:
        rb = scan_ring(t, ry)
        m = rb > B
        B = np.where(m, rb, B)
        C = np.where(m[..., None], np.array([1.0, .85, .95]), C)
    sb = star(t)
    m = sb > B
    B = np.where(m, sb, B)
    C = np.where(m[..., None], np.array([1.0, .90, .45]), C)

    B = B * fade
    m = SB > B
    B, C = np.where(m, SB, B), np.where(m[..., None], SC, C)
    C = C * (0.70 + 0.30 * np.clip(B * 1.3, 0, 1))[..., None]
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
    root.title("Christmas Tree")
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