# ASCII animations

Five small Python scripts that turn maths and images into animated, coloured ASCII art, drawn in a window instead of the terminal.
Everything is generated in code with NumPy and Pillow: no image files to download, no video, no extra assets.

| Script | What it draws |
| :-- | :-- |
| [`lilly.py`](lilly.py) | A lily that grows from a stem, forms a bud and opens into a pink-orange flower |
| [`connection.py`](connection.py) | A pair of eyes, a zoom into the pupil, then darkness full of sparks |
| [`saturno.py`](saturno.py) | Saturn, computed by a short formula and revealed cell by cell |
| [`TheStarryNight.py`](TheStarryNight.py) | Van Gogh's *The Starry Night* as moving coloured characters |
| [`christmas_tree.py`](christmas_tree.py) | A golden circle, a ring of light that builds a Christmas tree, then a star and coloured lights |

## Run it

You need Python 3 with Tk (the window library). The steps below are for macOS.

**First time**, in the Terminal, from the folder that contains the scripts:

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python3 lilly.py
```

**Every other time:**

```bash
cd path/to/ascii-animations
source venv/bin/activate
python3 lilly.py
```

While the environment is active you see `(venv)` at the start of the prompt. Run any of the other scripts the same way (`python3 connection.py`, `python3 saturno.py`, `python3 TheStarryNight.py`, `python3 christmas_tree.py`).

- Close the animation window with **Esc**.
- Leave the virtual environment with `deactivate`.

**If you see `No module named '_tkinter'`**, install Tk for your Python version and recreate the environment:

```bash
brew install python-tk@3.13      # use the same version as your python3
rm -rf venv
python3 -m venv venv && source venv/bin/activate && pip install -r requirements.txt
```

Each window is large (roughly 700 to 1200 pixels wide). If it does not fit your screen, lower `W` and `H` at the top of the script.

## How they work

All five scripts follow the same pipeline:

1. A **scene** function computes, for every cell of a grid of characters, a brightness from 0 to 1 and an RGB colour.
2. The brightness picks a character from a **ramp**, from empty (`" "`) to dense (`"@"`, `"$"`). More light means a denser character.
3. Each character is drawn once as a small image (a "stamp") and the stamps are tiled, tinted with the cell colour, into one picture.
4. The picture is shown in a Tk window and redrawn about 25 times per second (Saturn stops redrawing once it is complete).

What changes from script to script is the scene.

---

## lilly.py

<p align="center">
  <img src="assets/lilly.gif" alt="An ASCII lily growing, budding and opening" width="360">
</p>

A stem rises from the bottom with six leaves, a bud forms at the top and swells, then six petals fold back to reveal stamens and a pistil. Pollen drifts up before the scene fades and starts over.

The flower is built from curved strokes projected on a slightly tilted view. The loop lasts 22 seconds:

| Seconds | Stage |
| :-- | :-- |
| 0 to 6 | Stem and leaves |
| 5 to 9 | Bud appears |
| 9 to 13 | Bud swells |
| 13 to 19 | Lily opens |
| 19 to 22 | Fade out, then restart |

## connection.py

<p align="center">
  <img src="assets/connection.webp" alt="Two ASCII eyes, a zoom into the pupil and sparks in the dark" width="640">
</p>

Two eyes blink and drift their gaze, the camera zooms into the left pupil, and the picture turns into darkness with pink, violet and blue sparks. Then the eyes fade back in. The loop lasts 12 seconds:

| Seconds | Stage |
| :-- | :-- |
| 2 | The eyes blink |
| 3 to 6.5 | Zoom into the left pupil |
| 6.5 to 11.5 | Sparks in the dark |
| 11 to 12 | The eyes fade back in |

## saturno.py

<p align="center">
  <img src="assets/saturno.gif" alt="Saturn appearing cell by cell in gold characters" width="560">
</p>

The whole planet comes from one function, `cell(x, y)`. For every cell it works out whether the point lies on the sphere or on a ring (a tilted plane, with a gap at radius 1.8), and how much light it receives. The result is a number `q` from 0 to 255 that sets both the character (`" .:-=+*#%@"`) and the gold colour `rgb(q, q*85//100, q*60//100)`.

The cells appear row by row, faster and faster, over 7 seconds. Then the finished picture stays on screen until you press Esc.

## TheStarryNight.py

<p align="center">
  <img src="assets/TheStarryNight.gif" alt="The Starry Night painted with moving coloured characters" width="640">
</p>

The painting is embedded at the bottom of the file as base64 text, so there is nothing to download (this is why the file is much larger than the others). It is reduced to a grid of cells, and each cell reads its colour from the painting.

- **Moving sky.** At every instant the colours are read from slightly shifted positions. The shift changes with time, so the brush strokes in the sky seem to flow and the cypress sways.
- **Pulsing stars.** The brightest warm-coloured areas of the sky are the stars: they pulse and get a halo.
- **Painting in.** The picture appears from several starting points that grow like ink stains until they merge.

**In the window**

| Input | Effect |
| :-- | :-- |
| Click | Adds a new starting point, and sends out a golden ripple wherever the picture is already painted |
| `R` | Starts again from the beginning |
| `Esc` | Closes the window |

**Tweak it**

- `SEEDS` is the list of starting points, as `(x, y)` from 0 to 1: `(0, 0)` is the top-left corner, `(1, 1)` the bottom-right one.
- `WOBBLE` sets how much the sky moves (0 is still, 2 is very agitated).
- `SPEED` sets how fast the painting spreads.
- `W`, `H`, `FONT_PX` and `S` trade detail against speed.

## christmas_tree.py

<p align="center">
  <img src="assets/christmas_tree.gif" alt="A ring of light builds an ASCII Christmas tree, then the star and the lights turn on" width="400">
</p>

A golden circle fades in on the ground. A ring of light rises from it and the tree appears below the ring, from the base to the top: four tiers with scalloped edges and a trunk, all computed once. When the ring reaches the top the star lights up, and three garlands of coloured lights switch on one after the other. Two gifts appear at the foot of the tree, and the sky is full of twinkling stars. The loop lasts 16 seconds:

| Seconds | Stage |
| :-- | :-- |
| 0 to 1.5 | Golden circle |
| 1.2 to 7.2 | The ring builds the tree |
| 6.8 to 7.8 | The star lights up |
| 8 to 11 | Garlands switch on |
| 8.4 to 9.4 | Gifts appear |
| 14.6 to 16 | Fade out, then restart |

The shape of the tree is set by `TIERS` (top, bottom and maximum half-width of each tier), and the colours of the lights by `GAR_COL`.

---

## Notes

- The previews above were recorded from the scripts' own `render` functions, so they show the same frames as the window (at lower frame rate and size to keep the files small).
- *The Starry Night* is by Vincent van Gogh (1889), a public-domain painting.
