from __future__ import annotations

import html
import json
import math
import subprocess
from dataclasses import dataclass
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parent
FONT_PATH = ROOT / "assets" / "fonts" / "SpaceMono-Bold.ttf"
DIST = ROOT / "dist"
RENDERS = ROOT / "renders"

BASE = "#0A1128"
ICE = "#F5F7FA"
CYAN = "#00B4D8"
GREY = "#5C6670"

NORMAL_M = 10
SMALL_M = 10
MARK_MODULES = 8
CORNER_CUT_M = 2
NORMAL_APERTURE_M = 1
SMALL_APERTURE_M = 1.8


@dataclass(frozen=True)
class MarkSpec:
    name: str
    m: float
    aperture_m: float

    @property
    def size(self) -> float:
        return self.m * MARK_MODULES

    @property
    def cut(self) -> float:
        return self.m * CORNER_CUT_M


NORMAL = MarkSpec("normal", NORMAL_M, NORMAL_APERTURE_M)
SMALL = MarkSpec("small", SMALL_M, SMALL_APERTURE_M)


def fmt(value: float) -> str:
    if abs(value - round(value)) < 0.0001:
        return str(int(round(value)))
    return f"{value:.3f}".rstrip("0").rstrip(".")


def polygon_path(points: list[tuple[float, float]]) -> str:
    first, *rest = points
    commands = [f"M{fmt(first[0])},{fmt(first[1])}"]
    commands.extend(f"L{fmt(x)},{fmt(y)}" for x, y in rest)
    commands.append("Z")
    return " ".join(commands)


def rect_path(x: float, y: float, w: float, h: float) -> str:
    return f"M{fmt(x)},{fmt(y)} H{fmt(x + w)} V{fmt(y + h)} H{fmt(x)} Z"


def mark_body(spec: MarkSpec) -> list[tuple[float, float]]:
    size = spec.size
    cut = spec.cut
    return [
        (cut, 0),
        (size - cut, 0),
        (size, cut),
        (size, size - cut),
        (size - cut, size),
        (cut, size),
        (0, size - cut),
        (0, cut),
    ]


def mark_apertures(spec: MarkSpec) -> list[tuple[float, float, float, float]]:
    m = spec.m
    w = spec.aperture_m * m
    # The three apertures are module-derived and axis aligned. Top-left remains solid.
    return [
        (5 * m, 1 * m, w, w),
        (5 * m, 5 * m, w, w),
        (2 * m, 5 * m, w, w),
    ]


def mark_path(spec: MarkSpec) -> str:
    pieces = [polygon_path(mark_body(spec))]
    pieces.extend(rect_path(*rect) for rect in mark_apertures(spec))
    return " ".join(pieces)


def svg_document(width: float, height: float, body: str, view_box: str | None = None) -> str:
    box = view_box or f"0 0 {fmt(width)} {fmt(height)}"
    return "\n".join(
        [
            '<?xml version="1.0" encoding="UTF-8"?>',
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{fmt(width)}" height="{fmt(height)}" viewBox="{box}" role="img">',
            body,
            "</svg>",
            "",
        ]
    )


def mark_svg(spec: MarkSpec, fill: str, title: str) -> str:
    return svg_document(
        spec.size,
        spec.size,
        "\n".join(
            [
                f"  <title>{html.escape(title)}</title>",
                f'  <path d="{mark_path(spec)}" fill="{fill}" fill-rule="evenodd"/>',
            ]
        ),
    )


def load_font() -> tuple[TTFont, dict[int, str]]:
    font = TTFont(FONT_PATH)
    cmap = font.getBestCmap()
    if not cmap:
        raise RuntimeError("Space Mono Bold cmap is missing")
    return font, cmap


def glyph_path(font: TTFont, glyph_name: str, scale: float, x: float, baseline: float) -> str:
    glyph_set = font.getGlyphSet()
    pen = SVGPathPen(glyph_set)
    transform = TransformPen(pen, (scale, 0, 0, -scale, x, baseline))
    glyph_set[glyph_name].draw(transform)
    return pen.getCommands()


def text_to_path(text: str, font_size: float, tracking_em: float = 0.0) -> tuple[str, float]:
    font, cmap = load_font()
    units = font["head"].unitsPerEm
    scale = font_size / units
    hmtx = font["hmtx"]
    x = 0.0
    parts = []
    tracking = tracking_em * font_size
    for char in text:
        if char == " ":
            x += hmtx.metrics[cmap[ord(" ")]] [0] * scale + tracking
            continue
        glyph_name = cmap.get(ord(char))
        if glyph_name is None:
            raise RuntimeError(f"Glyph missing from Space Mono Bold: {char!r}")
        parts.append(glyph_path(font, glyph_name, scale, x, 0))
        x += hmtx.metrics[glyph_name][0] * scale + tracking
    return " ".join(parts), max(0, x - tracking)


def lockup_svg(name: str, icon_fill: str, word_fill: str, tagline_fill: str, one_color: bool = False) -> str:
    mark_size = 96
    margin_x = 34
    word_x = mark_size + margin_x
    word_path, word_width = text_to_path("TECHNOCORE", 58, tracking_em=-0.035)
    tagline_path, tagline_width = text_to_path("MANY AGENTS. ONE CORE.", 18, tracking_em=0.09)
    width = math.ceil(word_x + max(word_width, tagline_width) + 24)
    height = 138
    mark_scale = mark_size / NORMAL.size
    mark_transform = f"translate(12 21) scale({fmt(mark_scale)})"
    word_transform = f"translate({fmt(word_x)} 74)"
    tagline_transform = f"translate({fmt(word_x)} 110)"

    if one_color:
        icon_fill = word_fill
        tagline_fill = word_fill

    body = "\n".join(
        [
            f"  <title>{html.escape(name)}</title>",
            f'  <path d="{mark_path(NORMAL)}" fill="{icon_fill}" fill-rule="evenodd" transform="{mark_transform}"/>',
            f'  <path d="{word_path}" fill="{word_fill}" transform="{word_transform}"/>',
            f'  <path d="{tagline_path}" fill="{tagline_fill}" transform="{tagline_transform}"/>',
        ]
    )
    return svg_document(width, height, body)


def write_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8", newline="\n")


def render_png(svg_path: Path, png_path: Path, output_width: int) -> None:
    png_path.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [
            "node",
            str(ROOT / "render_svg.mjs"),
            str(svg_path),
            str(png_path),
            str(output_width),
        ],
        check=True,
        cwd=ROOT,
    )


def alpha_bbox(png_path: Path) -> tuple[int, int, int, int, int]:
    from PIL import Image

    image = Image.open(png_path).convert("RGBA")
    pixels = image.load()
    xs = []
    ys = []
    transparent_inside = 0
    for y in range(image.height):
      for x in range(image.width):
        alpha = pixels[x, y][3]
        if alpha:
            xs.append(x)
            ys.append(y)
        else:
            margin = image.width * 0.18
            if margin < x < image.width - margin and margin < y < image.height - margin:
                transparent_inside += 1
    if not xs:
        return (0, 0, 0, 0, transparent_inside)
    return (min(xs), min(ys), max(xs), max(ys), transparent_inside)


def readme() -> str:
    table = "\n".join(
        [
            "| Item | Value |",
            "| --- | --- |",
            f"| Module unit | `M = {NORMAL_M}` local units |",
            "| Mark body | `8M x 8M` solid octagon |",
            "| Corner cuts | `2M` at the four 45 degree corners |",
            f"| Normal apertures | Three `1M x 1M` true cutouts at `(5M,1M)`, `(5M,5M)`, `(2M,5M)` |",
            f"| Small master apertures | Three `{SMALL_APERTURE_M}M x {SMALL_APERTURE_M}M` true cutouts for sub-24px use |",
            "| Solid corner | Top-left corner intentionally remains unopened |",
        ]
    )
    rules = "\n".join(
        [
            "| Guideline | How this entry satisfies it |",
            "| --- | --- |",
            "| Aperture is a true cut | All mark SVGs use one compound path with `fill-rule=\"evenodd\"`; the apertures are transparent holes. |",
            "| Exactly one accent | Accent variants use only FLOP Cyan for the icon; wordmark is Base or Ice White and the tagline is Grey. One-color lockups use a single ink. |",
            "| Flat fills only | No gradients, glows, shadows, strokes, masks, filters, or opacity values are used. |",
            "| Grid-resolved vertices | Every body point is derived from `M`, `8M`, and `2M`; apertures are module-derived. |",
            "| Minimum size and small master | `mark-small-cyan.svg` widens apertures to 1.8M and is rendered at 16, 24, and 32px for inspection. |",
            "| Display type | Wordmark and tagline are Space Mono Bold converted to SVG path outlines. |",
            "| Distinct from diagonal-aperture entry | This mark uses three separate axis-aligned corner apertures, not a single stretched diagonal aperture. |",
        ]
    )
    return f"""# Technocore Mark Hybrid

![Technocore mascot cover](docs/technocore-mascot-cover.png)

Many agents. One core. This proposal presents Technocore as a friendly technical mascot: an octagonal protocol core with three visible agent access points and one intentionally solid reserve corner. The flat mark keeps the parent Chip's `8M` octagon and `2M` chamfer logic, while the rendered mascot turns the same idea into a social-ready graphic for YouTube and X.

## Mascot Graphics

| Asset | Purpose |
| --- | --- |
| `docs/technocore-mascot-cover.png` | 16:9 YouTube/X cover graphic with space for title overlay |
| `docs/technocore-mascot-square.png` | Square social preview / avatar-style mascot poster |

![Technocore square mascot](docs/technocore-mascot-square.png)

## Module Construction

{table}

## Deliverables

- `dist/mark-cyan.svg`
- `dist/mark-base.svg`
- `dist/mark-ice.svg`
- `dist/mark-small-cyan.svg`
- `dist/lockup-primary.svg`
- `dist/lockup-reverse.svg`
- `dist/lockup-onecolor-dark.svg`
- `dist/lockup-onecolor-light.svg`
- PNG exports in `dist/png/`
- Small-size render checks in `renders/`
- Social copy in `social/`

## Guideline Check

{rules}

## Generate

```bash
npm install
python -m pip install -r requirements.txt
python generate_assets.py
```

The generator prints the module measurements it used before writing assets, so the drawing and documentation stay tied to the same constants.

## Font

Space Mono Bold is sourced from the official Google Fonts `googlefonts/spacemono` repository and redistributed under the SIL Open Font License. See `assets/fonts/OFL.txt`.

## License

MIT for this artwork and generator. Space Mono remains under the SIL Open Font License.
"""


def main() -> None:
    if not FONT_PATH.exists():
        raise SystemExit(f"Missing font: {FONT_PATH}")

    DIST.mkdir(parents=True, exist_ok=True)
    RENDERS.mkdir(parents=True, exist_ok=True)

    measurements = {
        "M": NORMAL_M,
        "mark": "8M x 8M",
        "corner_cut": "2M at 45 degrees",
        "normal_apertures": [{"x": "5M", "y": "1M", "w": "1M", "h": "1M"}, {"x": "5M", "y": "5M", "w": "1M", "h": "1M"}, {"x": "2M", "y": "5M", "w": "1M", "h": "1M"}],
        "small_apertures": f"{SMALL_APERTURE_M}M x {SMALL_APERTURE_M}M",
        "colors": {"base": BASE, "ice": ICE, "cyan": CYAN, "grey": GREY},
    }
    print(json.dumps(measurements, indent=2))

    svgs = {
        "mark-cyan.svg": mark_svg(NORMAL, CYAN, "Technocore mark, cyan"),
        "mark-base.svg": mark_svg(NORMAL, BASE, "Technocore mark, base"),
        "mark-ice.svg": mark_svg(NORMAL, ICE, "Technocore mark, ice"),
        "mark-small-cyan.svg": mark_svg(SMALL, CYAN, "Technocore small-size mark, cyan"),
        "lockup-primary.svg": lockup_svg("Technocore lockup primary", CYAN, BASE, GREY),
        "lockup-reverse.svg": lockup_svg("Technocore lockup reverse", CYAN, ICE, GREY),
        "lockup-onecolor-dark.svg": lockup_svg("Technocore one-color lockup for dark grounds", ICE, ICE, ICE, one_color=True),
        "lockup-onecolor-light.svg": lockup_svg("Technocore one-color lockup for light grounds", BASE, BASE, BASE, one_color=True),
    }
    for filename, content in svgs.items():
        write_text(DIST / filename, content)

    write_text(ROOT / "README.md", readme())

    png_dir = DIST / "png"
    for filename in svgs:
        width = 2400 if filename.startswith("lockup") else 1024
        render_png(DIST / filename, png_dir / filename.replace(".svg", ".png"), width)

    small_checks = {}
    for size in [16, 24, 32]:
        target = RENDERS / f"mark-small-cyan-{size}px.png"
        render_png(DIST / "mark-small-cyan.svg", target, size)
        small_checks[f"{size}px"] = alpha_bbox(target)
    write_text(RENDERS / "small-render-check.json", json.dumps(small_checks, indent=2))
    print("Small render alpha bounding boxes and inner transparent samples:")
    print(json.dumps(small_checks, indent=2))


if __name__ == "__main__":
    main()
