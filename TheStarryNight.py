import time
import numpy as np

W, H = 170, 68          # colonne e righe di caratteri (proporzioni del dipinto: circa 1,25 : 1)
FONT_PX = 8             # grandezza del carattere (più piccolo = più dettaglio)
AR = W * 0.5 / H        # larghezza/altezza della scena (i caratteri sono alti il doppio di quanto sono larghi)
S = 3                   # quante letture del quadro per cella (più alto = più dettaglio)
SEEDS = [(0.17, 0.62), (0.42, 0.33), (0.88, 0.16), (0.62, 0.80)]   # punti di partenza (x, y) da 0 a 1
SEED_DELAY = 0.8        # secondi tra la partenza di un punto e la successiva
SPEED = 0.15            # quanto in fretta si allarga la pittura (altezze della finestra al secondo)
WOBBLE = 1.0            # intensità del movimento del cielo (0 = fermo, 2 = molto mosso)
VORTICI = 0.35          # quanto ruotano i vortici avanti e indietro (0 = fermi)
RAMP = np.array(list(" .:-=+*#%@"))          # scala semplice: la densità del carattere si legge come luce

A = 1.25                # larghezza / altezza del dipinto
PW, PH = W * S, H * S   # risoluzione interna del quadro dipinto

I, J = np.meshgrid(np.arange(W), np.arange(H))
X = (I + .5) / W * AR
Y = (J + .5) / H
GRAIN = np.random.default_rng(5).random((H, W))
NZ = 0.5 + 0.25 * np.sin(X * 23 + Y * 17) + 0.25 * np.sin(X * 41 - Y * 29)      # rumore fisso, per bordi irregolari
GX, GY = (I + .5) * S, (J + .5) * S              # centro di ogni cella, in pixel del quadro
OFFS = [(-.75, -.75), (.75, -.75), (-.75, .75), (.75, .75)]
SRC = LO = HI = STARM = GLOW = PH_ = WINM = None


# ---------------------------------------------------------------- dove sta ogni cosa (u, v da 0 a 1)
SWIRLS = [  # centro u, v, raggio, verso
    (0.505, 0.355, 0.20, 1),
    (0.710, 0.475, 0.095, 1),
]
STARS = [   # centro u, v, nucleo, alone, colore dell'alone
    (0.065, 0.015, 0.020, 0.065, (0.95, 0.82, 0.38)),
    (0.200, 0.145, 0.022, 0.068, (0.92, 0.70, 0.30)),
    (0.400, 0.025, 0.015, 0.048, (0.95, 0.82, 0.40)),
    (0.620, 0.045, 0.018, 0.058, (0.95, 0.82, 0.40)),
    (0.727, 0.210, 0.020, 0.068, (0.97, 0.86, 0.45)),
    (0.305, 0.315, 0.013, 0.042, (0.90, 0.85, 0.55)),
    (0.085, 0.485, 0.018, 0.062, (0.95, 0.82, 0.38)),
    (0.335, 0.540, 0.032, 0.118, (0.97, 0.93, 0.70)),
]
MOON = (0.945, 0.125, 0.085, 0.200)          # centro u, v, raggio della falce, alone
BANDS = [   # scie di pennellate chiare: punti (u, v), larghezza, colore
    ([(0.20, 0.60), (0.35, 0.615), (0.50, 0.62), (0.62, 0.61), (0.74, 0.595), (0.82, 0.56), (0.90, 0.49), (0.96, 0.44), (1.03, 0.41)],
     0.040, (0.88, 0.90, 0.84)),
    ([(0.26, 0.34), (0.30, 0.25), (0.38, 0.175), (0.48, 0.14), (0.58, 0.15), (0.65, 0.20), (0.68, 0.28)],
     0.024, (0.70, 0.75, 0.84)),
    ([(0.38, 0.46), (0.48, 0.50), (0.58, 0.505), (0.64, 0.47), (0.665, 0.41)],
     0.022, (0.72, 0.76, 0.84)),
    ([(0.78, 0.44), (0.85, 0.39), (0.92, 0.36), (1.02, 0.34)],
     0.030, (0.70, 0.76, 0.86)),
    ([(-0.02, 0.62), (0.05, 0.64), (0.10, 0.66)],
     0.040, (0.66, 0.73, 0.84)),
    ([(-0.02, 0.22), (0.04, 0.25), (0.10, 0.27), (0.135, 0.25)],
     0.035, (0.72, 0.76, 0.84)),
    ([(-0.02, 0.37), (0.05, 0.36), (0.11, 0.33)],
     0.030, (0.70, 0.75, 0.84)),
    ([(-0.02, 0.57), (0.04, 0.56), (0.10, 0.58)],
     0.025, (0.62, 0.70, 0.84)),
]
CYPRESS_L = [(0.02, 0.157), (0.10, 0.145), (0.20, 0.140), (0.30, 0.135), (0.40, 0.115), (0.50, 0.105), (0.60, 0.105),
             (0.70, 0.100), (0.80, 0.100), (0.90, 0.095), (1.00, 0.098)]                  # (v, u) del bordo sinistro
CYPRESS_R = [(0.02, 0.161), (0.10, 0.168), (0.20, 0.176), (0.30, 0.190), (0.40, 0.200), (0.50, 0.205), (0.55, 0.212),
             (0.60, 0.235), (0.65, 0.270), (0.70, 0.300), (0.75, 0.330), (0.80, 0.355), (0.85, 0.372), (0.90, 0.392),
             (0.95, 0.430), (1.00, 0.460)]                                                 # (v, u) del bordo destro
SPIKES = [  # fiamme laterali: punta u, v, base v, larghezza alla base
    (0.105, 0.29, 0.43, 0.014),
    (0.195, 0.20, 0.30, 0.012),
    (0.262, 0.582, 0.68, 0.028),
]
RIDGE = [(0.36, 0.75), (0.48, 0.70), (0.58, 0.665), (0.70, 0.655), (0.80, 0.650), (0.87, 0.610), (0.93, 0.585), (1.02, 0.555)]
VILLAGE_TOP = [(0.38, 0.83), (0.45, 0.815), (0.55, 0.80), (0.65, 0.81), (0.75, 0.79), (0.85, 0.80), (0.95, 0.815), (1.02, 0.81)]
# IL PAESE, copiato dal dipinto cella per cella: ogni lettera è una cella della finestra, con il suo colore.
# a = il più scuro ... i = il più chiaro, y = finestra accesa, spazio = lì c'è il cipresso (lo disegna già il programma).
TOWN_ROW, TOWN_COL = 52, 66                     # riga e colonna (nella griglia 170 x 68) della prima lettera
TOWN_COLORS = {                                  # i colori del paese, ripresi dal dipinto e un po' più contrastati
    "a": (0.04, 0.05, 0.09), "b": (0.09, 0.11, 0.19), "c": (0.14, 0.20, 0.44), "d": (0.20, 0.22, 0.32),
    "e": (0.24, 0.33, 0.62), "f": (0.44, 0.37, 0.28), "g": (0.42, 0.53, 0.80), "h": (0.64, 0.66, 0.70),
    "i": (0.80, 0.86, 0.96), "y": (1.00, 0.80, 0.30),
}
TOWN = [
    "bbbbbcccccegggfeceeeeedddegeeeggidcbcccceccceeeegeccecccggddddddddfdbbbabbbbdbfcbgbhefbbdhhddeddffffhhff",
    "bbbbbbbdccccehihhgffffgdedeeeeghiedgigggggggedfgggeddfffeeefddddddddfhhihfffdffdffddfffdddfhhhffhhghhhff",
    "cdcbbbdddfddddgehighgeeegedgeeciigfggggeeegeeeeeeegeggdgdefddcegghihgffccfhhhihfcgeccdffecdfhhheffhhihfd",
    "ccbbbbdeeggeeddefddddddeegggecdiihhihgggegggeeeegeecbcddabbadbdbdgdfgdeeefeghgffccecffeeeghiiggdddfhhbce",
    "bbbabfeeeefgfeecedbbbabffdaccddfafbghgccdeggegecfefeeeeedffddcbbbabbbdbbbbdgdbaccdedddddddeghgggeegfbdfg",
    "abbcceeegeggdeecggccddfddigbbddgdbbfcccccccbeeeeecegeeegfeegcccecccabcccbbcedcdffegeeghgeedggggggeeecadd",
    "dffdbbbcbabbaddbbbgiiiffhbiiddgiiadfdcbaaaadggcgdfdebbbccaabbdyyyaffaaaabccccccecccceccggddbdfddbbddbfff",
    "dddddddfffffbbbbabfhfdffdfbgggiifbbdbbeggedagccdbbdadbabbccecdabdbbddcbbdacacbcacbadcgegfhhhfbabfgfdfdcc",
    "  ccdbbbbbddbddyyagibfidbfibbghfdabghaecegfabbcbaadabfybbddeefafggggggggdaaaabbabaabcceddceecabaaaaaabba",
    "   dbabbbabdbabyyyhiddhaabiheiiegabgibaabaabababaabafyyybddfdcaddaaaabbbbyybdbbbbbabfbdfbecaaaaaabbbbddb",
    "   bddddcbbbaaaabbbdbbbaabadbiidegdbdaaaadfbaabaaaadaaaaaaaaaaababhgfyygefybddddfffdbaaaaaabdgeeeeeeeegh",
    "  abbbdfdbdddbbbdddddddbbabaabbbbbdddddddfdacdaaabbbaabaaabbaaabddcdddbbbabbfgghhhhbdfdbbbcdeddbabghhfdd",
    "    bbabbdddbbddfdcdfbfhhhhhhhhddddfdddddbadccdbbbbbbababbbbccdbdedfffccccabfhyyyhhbhhgaaeggggdbbbddfffd",
    "       bbbdbdbddddbaddfffffffffaaabyddyyffdbbababaaaaaaabaaccccdcefddcdeeddcccyyyhhabaaaabdfyydbbdddfdfb",
    "          adddbabdbaabbaaaaaaabadfdyfdyyyfdffhfffdfffddfdbfaacccdddaaaeeedcccccaaadcbbbbbbbbbffbbdbbaabd",
    "           ddfddfddddffddddfdcfdbiffbbyyfdffgffffgggfdfdbfhddbbbbddffabbfbdcccdccagggggggggeeefdbbddbaaa",
]
STEEPLE = (0.576, 0.645, 0.008, 0.77)            # la punta della guglia, sopra la mappa: u, v, mezza larghezza, v della base

PAL = {   # colori misurati sul dipinto: scuro, medio, chiaro
    "sky": [(0.09, 0.12, 0.36), (0.17, 0.22, 0.47), (0.40, 0.45, 0.62)],
    "swirl": [(0.14, 0.19, 0.42), (0.40, 0.46, 0.62), (0.74, 0.77, 0.82)],
    "cypress": [(0.12, 0.11, 0.10), (0.22, 0.20, 0.18), (0.34, 0.30, 0.26)],
    "hills": [(0.10, 0.13, 0.25), (0.19, 0.24, 0.40), (0.40, 0.46, 0.58)],
    "village": [(0.07, 0.08, 0.12), (0.20, 0.22, 0.30), (0.40, 0.45, 0.58)],
}

rng = np.random.default_rng(1889)               # l'anno del dipinto: stesso quadro a ogni avvio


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


# ---------------------------------------------------------------- il quadro, dipinto con formule
def interp_poly(pts, x):
    xs, ys = zip(*pts)
    return np.interp(x, xs, ys)


def poly_dist(pts, x, y):
    """Distanza da una spezzata (in coordinate del mondo) e tangente nel punto più vicino."""
    P = np.array([(u * A, v) for u, v in pts])
    best = np.full(np.shape(x), 1e9)
    tx = np.ones(np.shape(x))
    ty = np.zeros(np.shape(x))
    for a, b in zip(P[:-1], P[1:]):
        d = b - a
        L2 = (d ** 2).sum()
        s = np.clip(((x - a[0]) * d[0] + (y - a[1]) * d[1]) / L2, 0, 1)
        dist = np.hypot(x - a[0] - s * d[0], y - a[1] - s * d[1])
        m = dist < best
        best = np.where(m, dist, best)
        n = np.sqrt(L2)
        tx = np.where(m, d[0] / n, tx)
        ty = np.where(m, d[1] / n, ty)
    return best, tx, ty


def masks(x, y):
    u = x / A
    wav = 0.010 * np.sin(38 * y) + 0.006 * np.sin(91 * y + 1)                 # il bordo ondulato delle fiamme
    cyp = (u >= interp_poly([(v, uu) for v, uu in CYPRESS_L], y) - wav * y) & (u <= interp_poly([(v, uu) for v, uu in CYPRESS_R], y) + wav * (0.3 + y)) & (y > 0.02)
    tip = (y > 0.0) & (y <= 0.03) & (np.abs(u - 0.155) < 0.004 * (y / 0.03))
    cyp |= tip
    for tu, tv, bv, bw in SPIKES:
        f = np.clip((y - tv) / (bv - tv), 0, 1)
        cu = tu + (0.0 if tu < 0.2 else -0.01) * f
        cyp |= (y >= tv) & (y <= bv) & (np.abs(u - cu) < bw * f ** 0.8)
    hills = y > interp_poly(RIDGE, u)
    village = y > interp_poly(VILLAGE_TOP, u)
    return cyp, hills & ~cyp, village & ~cyp


def base(x, y):
    """Colore di fondo di ogni punto: cielo con vortici, scie, stelle, luna; poi colline, paese, cipresso."""
    u = x / A
    col = np.zeros(np.shape(x) + (3,))
    sky0 = np.array(PAL["sky"][1])
    col[:] = sky0 * (0.85 + 0.25 * u[..., None]) * (0.85 + 0.25 * y[..., None])
    light = np.zeros(np.shape(x))                          # quanto la zona è "chiara" (serve alle pennellate)
    for su, sv, R, spin in SWIRLS:
        dx, dy = x - su * A, y - sv
        r, th = np.hypot(dx, dy), np.arctan2(dy, dx)
        arms = 0.5 + 0.5 * np.sin(2 * np.pi * r / (R * 0.30) - spin * 2 * th + 0.8 * np.sin(5 * th + 9 * r))   # spirale a due bracci
        w = smooth(1.05, 0.75, r / R) * smooth(0.0, 0.12, r / R) * 0.85
        c = np.array(PAL["swirl"][0]) + (np.array(PAL["swirl"][2]) - np.array(PAL["swirl"][0])) * arms[..., None] ** 2.0
        col = col * (1 - w[..., None]) + c * w[..., None]
        light = np.maximum(light, w * arms * 0.8)
    for pts, wd, c in BANDS:
        d, _, _ = poly_dist(pts, x, y)
        w = np.exp(-(d / wd) ** 2) * 0.9
        col = col * (1 - w[..., None]) + np.array(c) * w[..., None]
        light = np.maximum(light, w)
    for su, sv, rc, rh, c in STARS:
        r = np.hypot(x - su * A, y - sv)
        ring = 0.55 + 0.45 * np.cos(2 * np.pi * r / (rh * 0.30))
        w = smooth(rh, rh * 0.45, r) * (0.45 + 0.55 * ring)
        col = col * (1 - w[..., None]) + np.array(c) * w[..., None]
        core = smooth(rc, rc * 0.4, r)
        col = col * (1 - core[..., None]) + np.array([1.0, 0.98, 0.85]) * core[..., None]
        light = np.maximum(light, np.maximum(w, core))
    mu, mv, mr, mh = MOON
    r = np.hypot(x - mu * A, y - mv)
    ring = 0.55 + 0.45 * np.cos(2 * np.pi * r / (mh * 0.22))
    w = smooth(mh, mh * 0.45, r) * (0.5 + 0.5 * ring)
    col = col * (1 - w[..., None]) + np.array([0.93, 0.85, 0.50]) * w[..., None]
    disk = smooth(mr, mr * 0.9, r)
    col = col * (1 - disk[..., None]) + np.array([0.95, 0.88, 0.50]) * disk[..., None]
    cres = disk * smooth(mr * 0.80, mr * 0.95, np.hypot(x - (mu + 0.028) * A, y - (mv - 0.022)))
    col = col * (1 - cres[..., None]) + np.array([0.97, 0.55, 0.15]) * cres[..., None]
    light = np.maximum(light, w)

    cyp, hills, village = masks(x, y)
    col = np.where(hills[..., None], np.array(PAL["hills"][1]) * (0.8 + 0.4 * (y[..., None] - 0.6) * 2), col)
    ridge_d = y - interp_poly(RIDGE, u)
    dark = hills & (ridge_d < 0.035) & (u > 0.84)
    col = np.where(dark[..., None], np.array([0.08, 0.10, 0.20]), col)
    col = np.where(village[..., None], np.array(PAL["village"][1]), col)
    col = np.where(cyp[..., None], np.array(PAL["cypress"][1]), col)
    light = np.where(cyp | hills | village, 0.15, light)
    return col, light


def flow(x, y):
    """Direzione delle pennellate in ogni punto."""
    u = x / A
    fx = np.ones(np.shape(x))
    fy = 0.12 * np.sin(6 * x + 2 * y)
    wsum = np.full(np.shape(x), 0.3)
    fx, fy = fx * 0.3, fy * 0.3
    for pts, wd, _ in BANDS:
        d, tx, ty = poly_dist(pts, x, y)
        w = np.exp(-(d / 0.10) ** 2) * 1.2
        fx, fy, wsum = fx + w * tx, fy + w * ty, wsum + w
    for su, sv, R, spin in SWIRLS:
        dx, dy = x - su * A, y - sv
        r = np.hypot(dx, dy) + 1e-6
        w = np.exp(-(r / R) ** 4) * 4.0
        tx, ty = -dy / r * spin - 0.22 * dx / r, dx / r * spin - 0.22 * dy / r
        fx, fy, wsum = fx + w * tx, fy + w * ty, wsum + w
    for su, sv, rc, rh, c in STARS + [(MOON[0], MOON[1], MOON[2], MOON[3], None)]:
        dx, dy = x - su * A, y - sv
        r = np.hypot(dx, dy) + 1e-6
        w = np.exp(-(r / (rh * 1.1)) ** 4) * 5.0
        fx, fy, wsum = fx + w * (-dy / r), fy + w * (dx / r), wsum + w
    cyp, hills, village = masks(x, y)
    fx = np.where(cyp, 0.30 * np.sin(14 * y + 5 * x), fx)
    fy = np.where(cyp, -1.0, fy)
    fx = np.where(hills & ~village, 1.0, fx)
    fy = np.where(hills & ~village, 0.45 * np.sin(28 * x + 3 * y), fy)
    fx = np.where(village, 1.0, fx)
    fy = np.where(village, 0.0, fy)
    n = np.hypot(fx, fy) + 1e-9
    return fx / n, fy / n


def paint(n_strokes=9000):
    jj, ii = np.mgrid[0:PH, 0:PW]
    X = (ii + 0.5) / PW * A
    Y = (jj + 0.5) / PH
    img, _ = base(X, Y)
    # pennellate: partono da punti a caso, seguono il flusso per un tratto, e prendono un colore della zona
    sx = rng.random(n_strokes) * A
    sy = rng.random(n_strokes)
    L = 0.018 + 0.04 * rng.random(n_strokes)
    col0, light = base(sx, sy)
    cyp, hills, village = masks(sx, sy)
    k = rng.random(n_strokes)
    shade = np.where(k < 0.35, 0.72, np.where(k < 0.75, 1.0, 1.40))[:, None]
    shade = shade * (0.9 + 0.2 * rng.random((n_strokes, 1)))
    scol = np.clip(col0 * shade, 0, 1)
    hi = (rng.random(n_strokes) < 0.45 * light) & ~cyp & ~hills
    scol = np.where(hi[:, None], np.clip(col0 * 0.4 + 0.62, 0, 1), scol)
    pale = (rng.random(n_strokes) < 0.12) & ~cyp & ~hills & ~village & (light < 0.3)
    scol = np.where(pale[:, None], np.array(PAL["sky"][2]), scol)
    cl = cyp & (rng.random(n_strokes) < 0.30)
    scol = np.where(cl[:, None], np.array(PAL["cypress"][2]) * (0.7 + 0.5 * rng.random((n_strokes, 1))), scol)
    cd = cyp & ~cl & (rng.random(n_strokes) < 0.5)
    scol = np.where(cd[:, None], np.array(PAL["cypress"][0]), scol)
    hl = hills & (rng.random(n_strokes) < 0.30)
    scol = np.where(hl[:, None], np.array(PAL["hills"][2]), scol)
    steps = 14
    pts = []
    for sgn in (1, -1):
        x, y = sx.copy(), sy.copy()
        for s in range(steps):
            fx, fy = flow(x, y)
            x, y = x + sgn * fx * L / (2 * steps), y + sgn * fy * L / (2 * steps)
            pts.append((x.copy(), y.copy()))
    order = np.arange(n_strokes)
    for x, y in pts:
        ii_ = np.rint(x / A * PW - 0.5).astype(int)
        jj_ = np.rint(y * PH - 0.5).astype(int)
        for di in (0, 1):
            i2 = ii_ + di
            ok = (i2 >= 0) & (i2 < PW) & (jj_ >= 0) & (jj_ < PH)
            img[jj_[ok], i2[ok]] = scol[order[ok]]
    # in primo piano: il paese, copiato cella per cella dalla mappa TOWN, e la punta della guglia
    cyp, hills, village = masks(X, Y)
    U = X / A
    for r, line in enumerate(TOWN):
        for c, ch in enumerate(line):
            if ch == " ":
                continue
            j0, i0 = (TOWN_ROW + r) * S, (TOWN_COL + c) * S
            grain = 0.92 + 0.16 * rng.random((S, S, 1))                  # un po' di grana da pennello
            img[j0:j0 + S, i0:i0 + S] = np.array(TOWN_COLORS[ch]) * grain
    su, sv, hw, bv = STEEPLE
    f = np.clip((Y - sv) / (bv - sv), 0, 1)
    steeple = (Y >= sv) & (Y <= bv) & (np.abs(U - su) < hw * f + 0.0015)
    img = np.where(steeple[..., None], np.array([0.55, 0.58, 0.63]), img)
    return np.clip(img, 0, 1).astype(np.float32)


# ---------------------------------------------------------------- preparazione e movimento
def init():
    """Dipinge il quadro e prepara stelle, finestre e contrasto."""
    global SRC, LO, HI, STARM, GLOW, PH_, WINM
    SRC = paint()
    lum = SRC @ np.array([.299, .587, .114], np.float32)
    LO, HI = np.percentile(lum, 1), np.percentile(lum, 99.5)
    cell = lum.reshape(H, S, W, S).mean((1, 3))      # luminosità media di ogni cella
    rgb = SRC.reshape(H, S, W, S, 3).mean((1, 3))
    warm = (rgb[..., 0] + rgb[..., 1]) / 2 - rgb[..., 2]    # stelle e luna sono gialle, le pennellate del cielo azzurre
    sky = Y < 0.66
    thr = np.percentile(cell[sky], 94)               # le stelle: la parte più luminosa del cielo...
    STARM = smooth(thr - 0.08, thr + 0.02, cell) * smooth(0.02, 0.15, warm) * sky   # ...e di colore caldo
    GLOW = np.clip(blur(STARM, 2) * 3.0, 0, 1)
    PH_ = ((I // 4) * 12.9898 + (J // 4) * 78.233) % 6.28    # ogni gruppetto di celle pulsa per conto suo
    WINM = np.zeros((H, W))                          # le finestre accese del paese
    for r, line in enumerate(TOWN):
        for c, ch in enumerate(line):
            if ch == "y":
                WINM[TOWN_ROW + r, TOWN_COL + c] = 1.0


def view(t):
    """Il quadro letto con uno spostamento che cambia nel tempo. Restituisce luce (H, W) e colore (H, W, 3)."""
    sky = smooth(0.72, 0.52, Y)                      # il movimento è forte nel cielo, nullo in basso
    cyp = smooth(0.34 * AR, 0.20 * AR, X) * (1.25 - Y)   # a sinistra c'è il cipresso: ondeggia di più
    dx = (4.0 * np.sin(Y * 14 + t * 0.9 + 2 * np.sin(X * 5 - t * 0.5)) * sky
          + 5.0 * np.sin(Y * 9 - t * 1.2) * cyp) * WOBBLE
    dy = 3.0 * np.sin(X * 11 - t * 0.8 + 1.5 * np.sin(Y * 6 + t * 0.4)) * sky * WOBBLE
    for k, (su, sv, R, spin) in enumerate(SWIRLS):   # i vortici ruotano avanti e indietro attorno al loro centro
        wx, wy = (GX - su * PW) / PW * A, (GY - sv * PH) / PH
        ang = VORTICI * np.sin(0.3 * t + 1.7 * k) * np.exp(-1.5 * (np.hypot(wx, wy) / R) ** 2) * spin
        ca, sa = np.cos(ang), np.sin(ang)
        dx = dx + (ca * wx - sa * wy - wx) * PW / A
        dy = dy + (sa * wx + ca * wy - wy) * PH
    acc = 0
    for ox, oy in OFFS:
        xx = np.clip((GX + dx + ox).astype(int), 0, PW - 1)
        yy = np.clip((GY + dy + oy).astype(int), 0, PH - 1)
        acc = acc + SRC[yy, xx]
    rgb = acc / 4
    lum = rgb @ np.array([.299, .587, .114], np.float32)
    B = np.clip((lum - LO) / (HI - LO), 0, 1) ** 0.55         # schiarisce le ombre: il dipinto è molto scuro
    B = np.clip(B + 0.9 * (B - blur(B)), 0, 1)               # accentua le pennellate
    C = rgb / np.maximum(rgb.max(-1), 0.35)[..., None]      # il colore dà il tono, il carattere dà la luce
    tw = 0.5 + 0.5 * np.sin(t * 2.0 + PH_)                   # le stelle pulsano e hanno un alone
    B = B + 0.30 * tw * STARM + 0.22 * GLOW * (0.5 + 0.5 * np.sin(t * 1.5 + PH_))
    g = (GLOW * 0.7)[..., None]
    C = C * (1 - g) + np.array([1.0, .95, .62]) * g
    flick = WINM * (0.55 + 0.45 * np.sin(t * 2.3 + PH_ * 3))  # le finestre tremolano
    B = np.maximum(B, flick)
    C = np.where((flick > 0)[..., None], np.array([1.0, .80, .30]), C)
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


if __name__ == "__main__":
    main()
