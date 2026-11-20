"""Connection: occhi -> zoom nella pupilla -> buio con scintille (in loop)."""

import time
import numpy as np

W, H = 170, 56          # colonne e righe di caratteri
FONT_PX = 11            # grandezza del carattere (più piccolo = più dettaglio)
PERIOD = 12.0           # durata del loop in secondi
RAMP = np.array(list(" .'`^\",:;Il!i><~+_-?][}{1)(|\\/tfjrxnuvczXYUJCLQ0OZmwqpdbkhao*#MW&8%B@$"))

rng = np.random.default_rng(7)
I, J = np.meshgrid(np.arange(W), np.arange(H))
U = (I - W / 2 + .5) * 0.5 / (H / 2)      # un carattere è alto circa il doppio di quanto è largo
V = (J - H / 2 + .5) / (H / 2)
GRAIN = rng.random((H, W))
SPARK_COLORS = [(1, .65, .85), (.8, .75, 1), (.65, .9, 1), (1, 1, 1)]
SPARKS = [(int(rng.integers(4, W - 4)), int(rng.integers(2, H - 2)), rng.random() * 6.28,
           SPARK_COLORS[int(rng.integers(0, 4))]) for _ in range(26)]

SKIN = np.array([1.0, 0.70, 0.68])
SCLERA = np.array([0.88, 0.94, 1.0])
AMBER = np.array([1.0, 0.68, 0.30])
BLUE = np.array([0.30, 0.80, 1.0])


def smooth(a, b, x):
    x = np.clip((np.asarray(x, dtype=float) - a) / (b - a), 0, 1)
    return x * x * (3 - 2 * x)


def blur(a):
    out = np.zeros_like(a)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            out += np.roll(np.roll(a, dy, 0), dx, 1)
    return out / 9


# ---------------------------------------------------------------- occhi
def eyes(t, zoom, cx, cy):
    """Restituisce luminosità (H,W) e colore (H,W,3) della scena degli occhi."""
    wx, wy = cx + U / zoom, cy + V / zoom
    blink = max(np.exp(-((t - tb) / 0.07) ** 2) for tb in (2.0, 9.6))
    opn = 1 - 0.95 * blink
    B = 0.30 + 0.10 * np.sin(wx * 13 + np.sin(wy * 9) * 2) * np.sin(wy * 11)
    T = np.tile(SKIN, (H, W, 1))
    for ex in (-0.80, 0.80):
        px, py = wx - ex, wy
        shape = np.clip(1 - (px / 0.58) ** 2, 0, None)
        up, lo = 0.31 * opn * shape ** 0.7, 0.17 * opn * shape ** 0.8
        inside = (py > -up) & (py < lo) & (shape > 0)
        gx, gy = 0.04 * np.sin(t * 0.9), 0.0
        ir = np.hypot(px - gx, py - gy)
        ang = np.arctan2(py - gy, px - gx)
        iris = 0.34 + 0.20 * np.sin(ang * 22) * smooth(0.08, 0.15, ir)
        iris = np.where(ir > 0.17, 0.14, iris)
        iris = np.where(ir < 0.085, 0.02, iris)
        hl = np.hypot(px - gx + 0.07, py - gy + 0.07) < 0.04
        iris = np.where(hl, 1.0, iris)
        sclera = 0.90 * (0.55 + 0.45 * smooth(0, 0.07, py + up))
        eye = np.where(ir < 0.20, iris, sclera)
        m = smooth(0.08, 0.17, ir)[..., None]
        eye_t = np.where((ir < 0.20)[..., None], AMBER * (1 - m) + BLUE * m, SCLERA)
        eye_t = np.where(hl[..., None], 1.0, eye_t)
        B = np.where(inside, eye, B)
        T = np.where(inside[..., None], eye_t, T)
        B = np.where((np.abs(py + up) < 0.025) & (shape > 0.02), 0.05, B)
        B = np.where((np.abs(py - lo) < 0.012) & (shape > 0.02), 0.20, B)
        lash = (py < -up) & (py > -up - 0.13 * np.sqrt(shape)) & (shape > 0.05) & (np.sin(px * 60) > 0.3)
        B = np.where(lash, 0.06, B)
        B = np.where((np.abs(py + up + 0.17) < 0.015) & (shape > 0.1), 0.30, B)
    B = B * (1 - 0.35 * np.hypot(U * 0.7, V) ** 2)
    B = B + 0.35 * blur(blur(np.clip(B - 0.75, 0, None)))     # alone attorno ai riflessi
    return B, T


# ---------------------------------------------------------------- scintille
def sparks(t, w):
    S = np.zeros((H, W))
    C = np.ones((H, W, 3))
    for ci, cj, ph, col in SPARKS:
        k = w * (0.5 + 0.5 * np.sin(t * 3 + ph))
        cells = [(0, 0, k)] + [(dx, 0, 0.45 * k / abs(dx)) for dx in (-2, -1, 1, 2)] \
                            + [(0, dy, 0.5 * k) for dy in (-1, 1)]
        for dx, dy, v in cells:
            if v > S[cj + dy, ci + dx]:
                S[cj + dy, ci + dx] = v
                C[cj + dy, ci + dx] = col
    return S, C


# ---------------------------------------------------------------- timeline
def scene(t):
    t %= PERIOD
    k = smooth(3, 6.5, t) if t < 9 else 0.0                  # zoom verso l'occhio sinistro
    zoom, cx = np.exp(k * np.log(4.5)), -0.80 * k
    we = 1 - smooth(5.8, 7.5, t) if t < 9 else smooth(11, 12, t)   # occhi: fuori e dentro
    sw = smooth(6.5, 7.5, t) * (1 - smooth(10.5, 11.5, t))         # scintille nel buio
    B, T = (eyes(t, zoom, cx, 0.0) if we > 0.001 else (np.zeros((H, W)), np.ones((H, W, 3))))
    B = B * we
    C = T * (0.70 + 0.30 * np.clip(B * 1.3, 0, 1))[..., None]
    if sw > 0.001:
        S, SC = sparks(t, sw)
        C = np.where((S > B)[..., None], SC, C)
        B = np.maximum(B, S)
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
    idx = np.rint(np.clip(B + (GRAIN - 0.5) * 0.06, 0, 1) * (len(RAMP) - 1)).astype(int)
    img = atlas[idx][..., None] * C[:, :, None, None, :]          # (H, W, gh, gw, 3)
    img = img.transpose(0, 2, 1, 3, 4).reshape(H * gh, W * gw, 3)
    return (np.clip(img, 0, 1) * 255).astype(np.uint8)


# ---------------------------------------------------------------- finestra
def main():
    import tkinter as tk
    from PIL import Image, ImageTk
    atlas, gw, gh = build_atlas()
    root = tk.Tk()
    root.title("The Connection")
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