"""Saturno, fatto di testo: le 18 righe di Python del video, ma in una finestra invece che nel terminale.

COME FUNZIONA (in breve)
1. La funzione cell(x, y) contiene la matematica del video: per ogni cella della griglia calcola
   quanta "luce" c'è (light) e la trasforma in un numero q da 0 a 255.
2. Da q si ricavano due cose: il carattere (più luce = carattere più denso, da " " a "@")
   e il colore (dorato: più luce = più chiaro).
3. Invece di print(), le celle vengono disegnate in un'immagine e mostrate nella finestra.
   Compaiono in ordine, riga per riga, sempre più in fretta, come nel video.
"""
import time
from math import sin
import numpy as np

W, H = 150, 42              # colonne e righe della griglia (x da -75 a 74, y da -21 a 20)
FONT_PX = 11                # grandezza del carattere
REVEAL = 7.0                # secondi che servono per disegnare tutto Saturno
CHARS = " .:-=+*#%@"        # dal meno denso al più denso


def cell(x, y):
    """Le righe del video: restituisce (q, i) = (luminosità 0-255, indice del carattere 0-9)."""
    a, b = x / 34, y / 20
    d = 1 - a * a - b * b                          # > 0: la cella è dentro la sfera
    v = (0.99 * b - 0.14 * a) / 0.22
    r = ((0.99 * a + 0.14 * b) ** 2 + v * v) ** 0.5   # distanza su un piano inclinato (gli anelli)
    ring = 1.3 < r < 2.2 and abs(r - 1.8) > 0.05      # siamo su un anello (con un varco a 1.8)?
    light = 0
    if ring and (d < 0 or v > 0):                  # anello davanti al pianeta
        light = 0.7 + 0.25 * sin(r * 11)
    elif d >= 0:                                   # superficie del pianeta
        light = 0.3 + 0.7 * d ** 0.5 - a / 4 + sin(v * 5) / 20
    q = int(min(max(light, 0), 0.99) * 256)
    return q, q * 10 // 256


# Calcolo di tutte le celle, una sola volta, in ordine di lettura (riga per riga).
Q = np.zeros((H, W), int)
IDX = np.zeros((H, W), int)
for y in range(-21, 21):
    for x in range(-75, 75):
        Q[y + 21, x + 75], IDX[y + 21, x + 75] = cell(x, y)
COLOR = np.stack([Q, Q * 85 // 100, Q * 60 // 100], -1) / 255.0    # il colore del video: rgb(q, q*85//100, q*60//100)
ORDER = np.arange(H * W).reshape(H, W)                              # numero d'ordine di ogni cella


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
    """Disegna una volta sola ogni carattere come piccola immagine (il 'timbro' di quel carattere)."""
    from PIL import Image, ImageDraw
    font = load_font(FONT_PX)
    gw = max(4, round(font.getlength("M")))
    gh = 2 * gw
    atlas = np.zeros((len(CHARS), gh, gw), np.float32)
    for n, ch in enumerate(CHARS):
        im = Image.new("L", (gw, gh), 0)
        ImageDraw.Draw(im).text((0, 1), ch, font=font, fill=255)
        atlas[n] = np.asarray(im, np.float32) / 255
    return np.clip(atlas * 1.35, 0, 1), gw, gh


def render(t, atlas, gw, gh):
    p = min(1.0, t / REVEAL)
    shown = int(H * W * p ** 1.8)                  # quante celle sono già comparse (sempre più veloce)
    idx = np.where(ORDER < shown, IDX, 0)
    img = atlas[idx][..., None] * COLOR[:, :, None, None, :]         # (H, W, gh, gw, 3)
    img = img.transpose(0, 2, 1, 3, 4).reshape(H * gh, W * gw, 3)
    return (np.clip(img, 0, 1) * 255).astype(np.uint8)


def main():
    import tkinter as tk
    from PIL import Image, ImageTk
    atlas, gw, gh = build_atlas()
    root = tk.Tk()
    root.title("Saturno")
    root.configure(bg="black")
    root.resizable(False, False)
    root.bind("<Escape>", lambda e: root.destroy())
    photo = ImageTk.PhotoImage(Image.fromarray(render(0, atlas, gw, gh)))
    tk.Label(root, image=photo, bd=0, highlightthickness=0, bg="black").pack()
    t0 = time.perf_counter()

    def step():
        t = time.perf_counter() - t0
        photo.paste(Image.fromarray(render(t, atlas, gw, gh)))
        if t < REVEAL:
            root.after(33, step)               # finché Saturno si sta disegnando
        # poi l'ultima immagine resta ferma nella finestra

    step()
    root.mainloop()


if __name__ == "__main__":
    main()