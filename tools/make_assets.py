"""Membuat ikon aplikasi & presplash (jalankan: python tools/make_assets.py)."""
import os
from PIL import Image, ImageDraw, ImageFont

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONT = os.path.join(BASE, "assets", "fa-solid-900.ttf")
BG, CREAM, TEAL = "#1B242A", "#F5E4C8", "#7EACB5"


def glyph(draw, xy, ch, size, fill):
    f = ImageFont.truetype(FONT, size)
    draw.text(xy, ch, font=f, fill=fill, anchor="mm")


def make_icon(path, size=512):
    img = Image.new("RGB", (size, size), BG)
    d = ImageDraw.Draw(img)
    r = int(size * 0.34)
    c = size // 2
    d.ellipse((c - r - size * 0.05, c - r - size * 0.05, c + r + size * 0.05, c + r + size * 0.05),
              fill="#243139")
    d.ellipse((c - r, c - r, c + r, c + r), fill=TEAL)
    glyph(d, (c, c), "\uf555", int(size * 0.36), BG)       # dompet
    img.save(path)


def make_presplash(path, size=1024):
    img = Image.new("RGB", (size, size), BG)
    d = ImageDraw.Draw(img)
    c, r = size // 2, int(size * 0.17)
    cy = int(size * 0.44)
    d.ellipse((c - r, cy - r, c + r, cy + r), fill=TEAL)
    glyph(d, (c, cy), "\uf555", int(size * 0.17), BG)
    f = ImageFont.truetype(os.path.join(os.path.dirname(__import__("kivy").__file__),
                                        "data", "fonts", "Roboto-Bold.ttf"), int(size * 0.055))
    d.text((c, int(size * 0.68)), "Catatan Pengeluaran", font=f, fill=CREAM, anchor="mm")
    img.save(path)


if __name__ == "__main__":
    out = os.path.join(BASE, "assets")
    make_icon(os.path.join(out, "icon.png"))
    make_presplash(os.path.join(out, "presplash.png"))
    print("OK")
