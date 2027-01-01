#!/usr/bin/env python3
"""Рисует иконки Take Coffee в assets/ (нужен Pillow: `pip install pillow`).

Запуск из корня репозитория:  python scripts/make_icons.py
Обычным пользователям запускать не нужно — готовые иконки уже лежат в assets/.
"""
from __future__ import annotations

import math
from pathlib import Path

from PIL import Image, ImageDraw

ASSETS = Path(__file__).resolve().parent.parent / "assets"
S = 1024  # супер-сэмплинг
ICO_SIZES = [(16, 16), (20, 20), (24, 24), (32, 32), (40, 40), (48, 48), (64, 64), (128, 128), (256, 256)]


def _vgrad(size: int, top: tuple[int, int, int], bottom: tuple[int, int, int]) -> Image.Image:
    img = Image.new("RGB", (1, size))
    px = img.load()
    for y in range(size):
        t = y / (size - 1)
        px[0, y] = tuple(round(a + (b - a) * t) for a, b in zip(top, bottom))
    return img.resize((size, size))


def _cup(draw: ImageDraw.ImageDraw, cup: str, coffee: str, steam: str, saucer: str,
         dx: int = 0, dy: int = 0, k: float = 1.0) -> None:
    """Чашка с блюдцем и паром; координаты заданы для холста 1024 и масштабируются k."""

    def p(x: float, y: float) -> tuple[float, float]:
        return (dx + (x - 512) * k + 512, dy + (y - 512) * k + 512)

    def box(x1: float, y1: float, x2: float, y2: float) -> list[float]:
        a, b = p(x1, y1), p(x2, y2)
        return [a[0], a[1], b[0], b[1]]

    def w(v: float) -> int:
        return max(1, round(v * k))

    # пар
    for x0, phase in ((398, 0), (512, 1), (626, 0)):
        pts = []
        steps = 36
        for i in range(steps + 1):
            t = i / steps
            y = 352 - t * 250
            x = x0 + (26 if phase else -26) * math.sin(t * math.pi * 2.0) * (0.35 + t * 0.65)
            pts.append(p(x, y))
        draw.line(pts, fill=steam, width=w(34), joint="curve")
        for pt in (pts[0], pts[-1]):
            r = w(17)
            draw.ellipse([pt[0] - r, pt[1] - r, pt[0] + r, pt[1] + r], fill=steam)
    # ручка
    draw.ellipse(box(628, 452, 884, 712), outline=cup, width=w(66))
    # блюдце
    draw.ellipse(box(196, 742, 828, 892), fill=saucer)
    # корпус
    draw.rounded_rectangle(box(286, 418, 742, 812), radius=w(150), fill=cup)
    # ободок и кофе
    draw.ellipse(box(270, 330, 758, 506), fill=cup)
    draw.ellipse(box(312, 356, 716, 482), fill=coffee)
    # блик на кофе
    draw.ellipse(box(372, 382, 520, 414), fill=saucer)


def _icon(active: bool, rounded: bool = True, size: int = S) -> Image.Image:
    if active:
        bg_top, bg_bottom = (245, 183, 98), (201, 118, 56)
        cup, coffee, steam, saucer = "#FFF7EC", "#5B3A22", "#FFF3E2", "#FBE7CC"
    else:
        bg_top, bg_bottom = (112, 96, 86), (72, 60, 53)
        cup, coffee, steam, saucer = "#D9D0C7", "#3A2C23", "#C9BFB6", "#BFB5AB"

    if rounded:
        mask = Image.new("L", (S, S), 0)
        ImageDraw.Draw(mask).rounded_rectangle([0, 0, S - 1, S - 1], radius=228, fill=255)
        img = _vgrad(S, bg_top, bg_bottom).convert("RGBA")
        # мягкая тень внизу
        shade = Image.new("RGBA", (S, S), (0, 0, 0, 0))
        ImageDraw.Draw(shade).ellipse([200, 800, 824, 920], fill=(0, 0, 0, 46))
        img = Image.alpha_composite(img, shade)
        img.putalpha(mask)
    else:
        img = Image.new("RGBA", (S, S), (0, 0, 0, 0))

    layer = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    _cup(ImageDraw.Draw(layer), cup, coffee, steam, saucer, dy=18, k=0.98)
    img = Image.alpha_composite(img, layer)
    return img.resize((size, size), Image.LANCZOS)


def main() -> None:
    ASSETS.mkdir(parents=True, exist_ok=True)
    active = _icon(True)
    idle = _icon(False)
    active.save(ASSETS / "coffee.ico", sizes=ICO_SIZES)
    idle.save(ASSETS / "coffee_idle.ico", sizes=ICO_SIZES)
    active.save(ASSETS / "coffee.icns")  # иконка для .app на macOS
    active.resize((256, 256), Image.LANCZOS).save(ASSETS / "coffee.png")
    active.resize((44, 44), Image.LANCZOS).save(ASSETS / "logo_44.png")
    plain = _icon(True, rounded=False, size=150)
    plain.save(ASSETS / "cup_plain.png")
    print("icons written to", ASSETS)


if __name__ == "__main__":
    main()
