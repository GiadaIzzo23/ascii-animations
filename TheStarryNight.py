"""The Starry Night: il dipinto vero di Van Gogh trasformato in caratteri colorati e animato.

L'immagine del dipinto è già incorporata in questo file (in fondo): non serve scaricare niente.

PER SCEGLIERE TU I PUNTI DI PARTENZA: modifica la lista SEEDS qui sotto.
Ogni punto è (x, y) con valori da 0 a 1: (0, 0) è l'angolo in alto a sinistra, (1, 1) quello in basso a destra.

COME FUNZIONA (in breve)
1. L'immagine viene ridotta a una griglia di W x H celle. Di ogni cella leggiamo il colore del dipinto.
2. La luminosità di quel colore sceglie il carattere (più luce = carattere più denso), e il colore tinge il carattere.
3. Per far "respirare" il dipinto, a ogni istante leggiamo i colori un po' spostati: lo spostamento (warp) cambia
   col tempo, così le pennellate del cielo sembrano scorrere e il cipresso ondeggia.
4. Le stelle sono le zone più luminose del cielo: le facciamo pulsare e aggiungiamo un alone.
5. La pittura compare da più punti di partenza che si allargano come una macchia finché si uniscono.
"""
import base64
import io
import time
import numpy as np

W, H = 170, 68          # colonne e righe di caratteri (proporzioni del dipinto: circa 1,25 : 1)
FONT_PX = 8             # grandezza del carattere (più piccolo = più dettaglio)
AR = W * 0.5 / H        # larghezza/altezza della scena (i caratteri sono alti il doppio di quanto sono larghi)
S = 3                   # quante letture dell'immagine per cella (più alto = più dettaglio)
SEEDS = [(0.17, 0.62), (0.42, 0.33), (0.88, 0.16), (0.62, 0.80)]   # punti di partenza (x, y) da 0 a 1
SEED_DELAY = 0.8        # secondi tra la partenza di un punto e la successiva
SPEED = 0.15            # quanto in fretta si allarga la pittura (altezze della finestra al secondo)
WOBBLE = 1.0            # intensità del movimento del cielo (0 = fermo, 2 = molto mosso)
RAMP = np.array(list(" .:-=+*#%@"))          # scala semplice: la densità del carattere si legge come luce

I, J = np.meshgrid(np.arange(W), np.arange(H))
X = (I + .5) / W * AR
Y = (J + .5) / H
GRAIN = np.random.default_rng(5).random((H, W))
NZ = 0.5 + 0.25 * np.sin(X * 23 + Y * 17) + 0.25 * np.sin(X * 41 - Y * 29)      # rumore fisso, per bordi irregolari
GX, GY = (I + .5) * S, (J + .5) * S              # centro di ogni cella, in pixel dell'immagine ridotta
OFFS = [(-.75, -.75), (.75, -.75), (-.75, .75), (.75, .75)]
SRC = LO = HI = STARM = GLOW = PH = None


def smooth(a, b, x):
    x = np.clip((np.asarray(x, dtype=float) - a) / (b - a), 0, 1)
    return x * x * (3 - 2 * x)


def blur(a, n=1):
    for _ in range(n):
        out = np.zeros_like(a)
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                out += np.roll(np.roll(a, dy, 0), dx, 1)
        a = out / 9
    return a


# ---------------------------------------------------------------- l'immagine del dipinto
def init():
    """Legge il dipinto e prepara tutto quello che serve all'animazione."""
    global SRC, LO, HI, STARM, GLOW, PH
    from PIL import Image
    im = Image.open(io.BytesIO(base64.b64decode("".join(IMAGE_B64.split())))).convert("RGB")
    w, h = im.size
    if w / h > AR:                                   # ritaglio al centro con le proporzioni della griglia
        nw = int(h * AR)
        im = im.crop(((w - nw) // 2, 0, (w - nw) // 2 + nw, h))
    else:
        nh = int(w / AR)
        im = im.crop((0, (h - nh) // 2, w, (h - nh) // 2 + nh))
    SRC = np.asarray(im.resize((W * S, H * S), Image.LANCZOS), np.float32) / 255
    lum = SRC @ np.array([.299, .587, .114], np.float32)
    LO, HI = np.percentile(lum, 1), np.percentile(lum, 99.5)
    cell = lum.reshape(H, S, W, S).mean((1, 3))      # luminosità media di ogni cella
    rgb = SRC.reshape(H, S, W, S, 3).mean((1, 3))
    warm = (rgb[..., 0] + rgb[..., 1]) / 2 - rgb[..., 2]    # stelle e luna sono gialle, le pennellate del cielo sono azzurre
    sky = Y < 0.66
    thr = np.percentile(cell[sky], 94)               # le stelle: la parte più luminosa del cielo...
    STARM = smooth(thr - 0.08, thr + 0.02, cell) * smooth(0.02, 0.15, warm) * sky   # ...e di colore caldo
    GLOW = np.clip(blur(STARM, 2) * 3.0, 0, 1)
    PH = ((I // 4) * 12.9898 + (J // 4) * 78.233) % 6.28    # ogni gruppetto di celle pulsa per conto suo


# ---------------------------------------------------------------- scena
def view(t):
    """Il dipinto letto con uno spostamento che cambia nel tempo. Restituisce colore (H, W, 3) e luce (H, W)."""
    sky = smooth(0.72, 0.52, Y)                      # il movimento è forte nel cielo, nullo in basso
    cyp = smooth(0.34 * AR, 0.20 * AR, X) * (1.25 - Y)   # a sinistra c'è il cipresso: ondeggia di più
    dx = (4.0 * np.sin(Y * 14 + t * 0.9 + 2 * np.sin(X * 5 - t * 0.5)) * sky
          + 5.0 * np.sin(Y * 9 - t * 1.2) * cyp) * WOBBLE
    dy = 3.0 * np.sin(X * 11 - t * 0.8 + 1.5 * np.sin(Y * 6 + t * 0.4)) * sky * WOBBLE
    acc = 0
    for ox, oy in OFFS:
        xx = np.clip((GX + dx + ox).astype(int), 0, W * S - 1)
        yy = np.clip((GY + dy + oy).astype(int), 0, H * S - 1)
        acc = acc + SRC[yy, xx]
    rgb = acc / 4
    lum = rgb @ np.array([.299, .587, .114], np.float32)
    B = np.clip((lum - LO) / (HI - LO), 0, 1) ** 0.55         # schiarisce le ombre: il dipinto è molto scuro
    B = np.clip(B + 0.9 * (B - blur(B)), 0, 1)               # accentua le pennellate
    C = rgb / np.maximum(rgb.max(-1), 0.35)[..., None]      # il colore dà il tono, il carattere dà la luce
    tw = 0.5 + 0.5 * np.sin(t * 2.0 + PH)                    # le stelle pulsano e hanno un alone
    B = B + 0.30 * tw * STARM + 0.22 * GLOW * (0.5 + 0.5 * np.sin(t * 1.5 + PH))
    g = (GLOW * 0.7)[..., None]
    C = C * (1 - g) + np.array([1.0, .95, .62]) * g
    return B, C


class State:
    def __init__(self):
        self.reset()

    def reset(self):
        self.t0 = time.perf_counter()
        self.seeds = [(x, y, i * SEED_DELAY) for i, (x, y) in enumerate(SEEDS)]
        self.ripples = []

    def add(self, nx, ny, t):
        self.seeds.append((nx, ny, t))
        self.ripples.append((nx, ny, t))


def scene(t, st):
    B, C = view(t)
    cover = np.full((H, W), -1.0)                                     # da ogni punto la pittura si allarga
    for sx, sy, t0 in st.seeds:
        if t < t0:
            continue
        d = np.hypot(X - sx * AR, Y - sy) + 0.05 * NZ
        cover = np.maximum(cover, (0.02 + SPEED * (t - t0) - d) / 0.04)
    vis = np.clip(cover, 0, 1)
    edge = np.sin(np.pi * vis)                                        # bagliore sul bordo della pittura
    B = B * vis + 0.45 * edge
    C = C * (1 - 0.6 * edge[..., None]) + np.array([1.0, .85, .5]) * 0.6 * edge[..., None]
    for nx, ny, t0 in st.ripples:                                     # onde dorate dai clic
        age = t - t0
        if 0 < age < 7:
            d = np.hypot(X - nx * AR, Y - ny)
            ring = np.exp(-((d - 0.22 * age) / 0.03) ** 2) * np.exp(-age / 2.5) * vis
            B = B + 0.5 * ring
            C = C * (1 - ring[..., None]) + np.array([1.0, .85, .45]) * ring[..., None]
    return np.clip(B, 0, 1), np.clip(C, 0, 1)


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


def render(t, st, atlas, gw, gh):
    B, C = scene(t, st)
    idx = np.rint(np.clip(B + (GRAIN - 0.5) * 0.04 * (B > 0.02), 0, 1) * (len(RAMP) - 1)).astype(int)
    img = atlas[idx][..., None] * C[:, :, None, None, :]              # (H, W, gh, gw, 3)
    img = img.transpose(0, 2, 1, 3, 4).reshape(H * gh, W * gw, 3)
    return (np.clip(img, 0, 1) * 255).astype(np.uint8)


# ---------------------------------------------------------------- finestra
def main():
    init()
    import tkinter as tk
    from PIL import Image, ImageTk
    atlas, gw, gh = build_atlas()
    st = State()
    root = tk.Tk()
    root.title("The Starry Night")
    root.configure(bg="black")
    root.resizable(False, False)
    root.bind("<Escape>", lambda e: root.destroy())
    root.bind("<Key-r>", lambda e: st.reset())
    photo = ImageTk.PhotoImage(Image.fromarray(render(0, st, atlas, gw, gh)))
    label = tk.Label(root, image=photo, bd=0, highlightthickness=0, bg="black", cursor="crosshair")
    label.pack()
    label.bind("<Button-1>", lambda e: st.add(e.x / (W * gw), e.y / (H * gh), time.perf_counter() - st.t0))

    def step():
        s = time.perf_counter()
        photo.paste(Image.fromarray(render(s - st.t0, st, atlas, gw, gh)))
        root.after(max(1, 40 - int((time.perf_counter() - s) * 1000)), step)   # continua finché la finestra è aperta

    step()
    root.mainloop()


# ---------------------------------------------------------------- l'immagine del dipinto (dati)
# Il dipinto, ridotto e salvato come testo (JPEG in base64). Non serve toccarlo.
IMAGE_B64 = """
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
"""


if __name__ == "__main__":
    main()