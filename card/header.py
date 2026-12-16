"""Render the animated profile header (dark and light SVG).

The name is drawn in a contribution-style grid: quiet background squares fade
in, then the name lights up column by column, square by square, and the
subtitle and fact chips below build in one after another. Everything (name,
words, colours, sizes, timings, the pixel font) comes from header.json.

    python card/header.py --out dist

Standard library only, like build.py, so the workflow needs no pip install.
"""

import argparse
import json
import random
from pathlib import Path
from xml.sax.saxutils import escape

HERE = Path(__file__).resolve().parent
FONT = "-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif"


def text_width(s: str, size: float) -> float:
    return len(s) * size * 0.58


def name_columns(name: str, font: dict, g: dict) -> list:
    """List of columns; each column is a list of row flags for the name."""
    cols = []
    for i, ch in enumerate(name):
        if ch == " ":
            cols += [[False] * g["rows"]] * g["space_cols"]
            continue
        glyph = font.get(ch.upper())
        if glyph is None:
            raise SystemExit(f"header.json font has no glyph for {ch!r}")
        width = len(glyph[0])
        for x in range(width):
            cols.append([glyph[y][x] == "1" for y in range(g["rows"])])
        if i < len(name) - 1 and name[i + 1] != " ":
            cols += [[False] * g["rows"]] * g["letter_gap"]
    return cols


def render(cfg: dict, theme: str) -> str:
    g, tm, t = cfg["grid"], cfg["timing_s"], cfg["themes"][theme]
    levels = t["levels"]
    cols = name_columns(cfg["name"], cfg["font"], g)
    m = g["margin_cols"]
    ncols = len(cols) + 2 * m
    pitch = g["cell"] + g["gap"]
    grid_w = ncols * pitch - g["gap"]
    grid_h = g["rows"] * pitch - g["gap"]
    pad = 20
    W = grid_w + 2 * pad
    y_sub = pad + grid_h + 34
    y_chip = y_sub + 22
    H = y_chip + 26 + pad

    rnd = random.Random(g["seed"])
    weights = cfg["background_levels"]
    name_end = tm["name_start"] + len(cols) * tm["per_column"]

    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
           f'role="img" aria-label="{escape(cfg["name"].title())}: {escape(cfg["subtitle"])}. {escape(". ".join(cfg["facts"]))}">']
    out.append("<style>"
               "@keyframes bg{from{opacity:0}to{opacity:1}}"
               "@keyframes lit{0%{opacity:0;transform:scale(.3)}70%{opacity:1;transform:scale(1.18)}100%{opacity:1;transform:scale(1)}}"
               f"@keyframes shimmer{{0%,88%,100%{{fill:{levels[-1]}}}94%{{fill:{levels[-2]}}}}}"
               "@keyframes rise{from{opacity:0;transform:translateY(6px)}to{opacity:1;transform:none}}"
               ".c{transform-box:fill-box;transform-origin:center}"
               "@media (prefers-reduced-motion: reduce){*{animation:none!important;opacity:1!important}}"
               "</style>")
    out.append(f'<rect width="{W}" height="{H}" rx="10" fill="{t["bg"]}"/>')

    for cx in range(ncols):
        ci = cx - m
        for ry in range(g["rows"]):
            x = pad + cx * pitch
            y = pad + ry * pitch
            on = 0 <= ci < len(cols) and cols[ci][ry]
            if on:
                d = tm["name_start"] + ci * tm["per_column"] + ry * tm["per_column"] / g["rows"]
                out.append(f'<rect class="c" x="{x}" y="{y}" width="{g["cell"]}" height="{g["cell"]}" rx="2" fill="{levels[-1]}" '
                           f'style="opacity:0;animation:lit .35s ease-out {d:.3f}s forwards,'
                           f'shimmer {tm["shimmer_period"]}s ease-in-out {name_end + ci * tm["per_column"]:.2f}s infinite"/>')
            else:
                lvl = rnd.choices(range(len(weights)), weights=weights)[0]
                # weights decide the levels; the name always uses the brightest one
                out.append(f'<rect x="{x}" y="{y}" width="{g["cell"]}" height="{g["cell"]}" rx="2" fill="{levels[lvl]}" '
                           f'style="opacity:0;animation:bg {tm["background_fade"]}s ease-out {rnd.uniform(0, tm["name_start"]):.2f}s forwards"/>')

    t0 = name_end + tm["after_name"]
    out.append(f'<text x="{pad}" y="{y_sub}" font-family="{FONT}" font-size="15" font-weight="600" fill="{t["text"]}" '
               f'style="opacity:0;animation:rise .5s ease-out {t0:.2f}s forwards">{escape(cfg["subtitle"])}</text>')
    x = pad
    for i, fact in enumerate(cfg["facts"]):
        w = len(fact) * 12 * cfg.get("chip_char_width", 0.58) + 30
        d = t0 + (i + 1) * tm["per_fact"]
        out.append(f'<g style="opacity:0;animation:rise .5s ease-out {d:.2f}s forwards">'
                   f'<rect x="{x:.0f}" y="{y_chip}" width="{w:.0f}" height="24" rx="12" fill="{t["chip"]}" stroke="{t["border"]}"/>'
                   f'<circle cx="{x + 12:.0f}" cy="{y_chip + 12}" r="3.5" fill="{levels[-2]}"/>'
                   f'<text x="{x + 21:.0f}" y="{y_chip + 16}" font-family="{FONT}" font-size="12" fill="{t["text"]}">{escape(fact)}</text></g>')
        x += w + 8
    out.append("</svg>")
    return "\n".join(out)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="dist")
    args = ap.parse_args()
    cfg = json.loads((HERE / "header.json").read_text(encoding="utf-8"))
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    for theme in cfg["themes"]:
        (out / f"header-{theme}.svg").write_text(render(cfg, theme), encoding="utf-8")
    print(f"wrote {len(cfg['themes'])} headers to {out}/")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
