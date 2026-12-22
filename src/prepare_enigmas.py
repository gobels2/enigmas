"""Make the colouring picture of the last page: art/cat-pair.jpg turned into line art.

    python src/prepare_enigmas.py      -> src/art/colorir-gatos.png

The picture is in the repository already. Run this only after a change to cat-pair.jpg or to the numbers below.
The thin dark lines (pencil, whiskers) and the edges of the dark fur become black lines on white paper.
"""
import pathlib

import numpy as np
from PIL import Image, ImageFilter

ART = pathlib.Path(__file__).resolve().parent / "art"


def line_art(name: str, out: pathlib.Path, width: int = 1600) -> None:
    im = Image.open(ART / f"{name}.jpg").convert("L")
    im = im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)
    soft = im.filter(ImageFilter.GaussianBlur(1.2))
    closed = soft.filter(ImageFilter.MaxFilter(15)).filter(ImageFilter.MinFilter(15))
    thin = np.asarray(closed).astype(int) - np.asarray(soft).astype(int)          # dark lines thinner than 15 px
    gy, gx = np.gradient(np.asarray(soft.filter(ImageFilter.GaussianBlur(2))).astype(float))
    line = (thin > 38) | (np.hypot(gx, gy) > 16)                                  # and the edges of the dark fur
    art = Image.fromarray(np.where(line, 0, 255).astype(np.uint8))
    art = art.filter(ImageFilter.MedianFilter(5))                                 # no loose specks
    art = art.filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(1.1)).point(lambda v: 0 if v < 150 else 255)
    art.filter(ImageFilter.GaussianBlur(0.6)).save(out)
    print("line art:", out)


if __name__ == "__main__":
    line_art("cat-pair", ART / "colorir-gatos.png")
