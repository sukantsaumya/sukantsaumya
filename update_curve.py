"""Draw India's government bond yield curve from Aureus's daily data (standard library only)."""
import json
import math
import sys
import urllib.request
from datetime import date
from pathlib import Path

DATA_URL = "https://raw.githubusercontent.com/sukantsaumya/aureus/main/site/public/data/india.json"
OUT = Path(__file__).parent / "assets"
THEMES = {
    "dark": dict(fg="#e6edf3", muted="#8b949e", grid="#21262d", line="#3fb950", bg="#0d1117"),
    "light": dict(fg="#1f2328", muted="#59636e", grid="#d8dee4", line="#1a7f37", bg="#ffffff"),
}
W, H = 846, 330
LEFT, RIGHT, TOP, BOTTOM = 52, 24, 92, 40
TICKS = [(0.25, "3M"), (1, "1Y"), (2, "2Y"), (5, "5Y"), (10, "10Y"), (15, "15Y"), (30, "30Y"), (40, "40Y")]


def load():
    with urllib.request.urlopen(DATA_URL, timeout=30) as r:
        return json.load(r)["curve"]


def draw(curve, c):
    bonds = [p for p in curve["points"] if p["issuer"] == "Centre"]
    first, last = min(p["years"] for p in bonds), max(p["years"] for p in bonds)
    # Rows are [years, Nelson-Siegel, Svensson]; stop at the longest bond, no extrapolation.
    rows = [(y, ns) for y, ns, _ in curve["fit"]["curve"]]
    fit = [p for p in rows if first <= p[0] <= last]
    if len(bonds) < 4 or len(fit) < 10:
        raise ValueError("not enough data to draw a curve")
    before = [p for p in rows if p[0] < first]
    if before:  # start the line exactly at the shortest bond
        (y0, v0), (y1, v1) = before[-1], fit[0]
        fit.insert(0, (first, v0 + (v1 - v0) * (first - y0) / (y1 - y0)))

    values = [p["ytm"] for p in bonds] + [v for _, v in fit]
    lo, hi = math.floor(min(values) * 2) / 2, math.ceil(max(values) * 2) / 2
    span = math.sqrt(last * 1.02) - math.sqrt(first * 0.8)

    def x(years):  # square-root scale: the short end is where the bonds bunch up
        return LEFT + (math.sqrt(years) - math.sqrt(first * 0.8)) / span * (W - LEFT - RIGHT)

    def y(ytm):
        return H - BOTTOM - (ytm - lo) / (hi - lo) * (H - TOP - BOTTOM)

    ten = min(bonds, key=lambda p: abs(p["years"] - 10))
    day = date.fromisoformat(curve["date"])
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" '
        f'aria-label="India government bond yield curve, {day:%d %b %Y}. 10-year yield {ten["ytm"]:.2f}%.">',
        "<style>text{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,'DejaVu Sans Mono',monospace;font-size:12px}"
        "</style>",
        f'<text x="0" y="20" fill="{c["fg"]}" style="font-size:15px;font-weight:600">What India pays to borrow</text>',
        f'<text x="0" y="42" fill="{c["muted"]}">Government bond yields by maturity, {day.day} {day:%b %Y}</text>',
        f'<text x="{W}" y="24" text-anchor="end" fill="{c["line"]}" style="font-size:24px;font-weight:600">{ten["ytm"]:.2f}%</text>',
        f'<text x="{W}" y="42" text-anchor="end" fill="{c["muted"]}">10-year</text>',
    ]
    v = lo
    while v <= hi + 1e-9:
        out.append(f'<line x1="{LEFT}" x2="{W - RIGHT}" y1="{y(v):.1f}" y2="{y(v):.1f}" stroke="{c["grid"]}"/>')
        out.append(f'<text x="{LEFT - 10}" y="{y(v) + 4:.1f}" text-anchor="end" fill="{c["muted"]}">{v:.1f}%</text>')
        v += 0.5
    for years, label in TICKS:
        if first * 0.8 <= years <= last * 1.02:
            out.append(f'<text x="{x(years):.1f}" y="{H - 14}" text-anchor="middle" fill="{c["muted"]}">{label}</text>')
    path = "M" + "L".join(f"{x(a):.1f} {y(b):.1f}" for a, b in fit)
    out.append(f'<path d="{path}" fill="none" stroke="{c["line"]}" stroke-width="2.5" stroke-linecap="round"/>')
    for p in bonds:
        out.append(f'<circle cx="{x(p["years"]):.1f}" cy="{y(p["ytm"]):.1f}" r="4.5" fill="{c["bg"]}" stroke="{c["fg"]}" stroke-width="2"/>')
    return "\n".join(out + ["</svg>\n"])


def main():
    curve = json.loads(Path(sys.argv[1]).read_text())["curve"] if len(sys.argv) > 1 else load()
    drawn = {name: draw(curve, colours) for name, colours in THEMES.items()}  # draw both before writing either
    OUT.mkdir(exist_ok=True)
    for name, svg in drawn.items():
        (OUT / f"curve-{name}.svg").write_text(svg)
    print("drew curve for", curve["date"])


if __name__ == "__main__":
    main()
