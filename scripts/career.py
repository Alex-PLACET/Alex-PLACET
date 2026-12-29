# Renders career.svg and career-narrow.svg (phones): animated timeline, newest first. Edit JOBS, then rerun.
# CSS inside the SVG: entries slide in once, then a spark climbs the line and the current job pulses.
import os
from pathlib import Path
from textwrap import wrap

os.chdir(Path(__file__).resolve().parents[1])  # outputs live at the repository root
JOBS = [  # dates, company, what, colour
    ("Mar 2024 – now", "QuantStack", "Apache Arrow in C++20 (Sparrow), WebAssembly packaging", "#58a6ff"),
    ("Jun – Dec 2023", "Cintoo", "Senior C++ engineer: laser scans, 3D visualisation", "#a371f7"),
    ("Nov 2022 – Apr 2023", "Quandela", "Performance of the Perceval photonic quantum simulator", "#db61a2"),
    ("Jun 2021 – Nov 2022", "Cintoo", "Point clouds, 3D mesh processing, C++ modernisation", "#a371f7"),
    ("Jan 2019 – Jun 2021", "DxO", "Image processing engine of the Nik Collection", "#e3883e"),
    ("Apr 2014 – Dec 2018", "Mensia Technologies", "Real-time EEG processing, drivers and SDKs for medtech", "#3fb950"),
    ("Jun – Dec 2012", "Texas Instruments", "Internship: OpenCL image processing on OMAP", "#f85149"),
]
STEP = 0.25  # seconds between two entries, oldest first


def render(path, W, ROW, X, narrow):
    END = ROW * (len(JOBS) - 1) + 20
    # Only "from" states are animated: without animation support everything is simply visible.
    css = f"""
.e{{animation:in .6s ease-out both}}
.line{{stroke-dasharray:{END};animation:draw {STEP * len(JOBS):.2f}s linear both}}
.spark{{animation:climb 5s ease-in-out infinite}}
.pulse{{transform-box:fill-box;transform-origin:center;animation:pulse 2s ease-out infinite}}
@keyframes in{{from{{opacity:0;transform:translateX(24px)}}}}
@keyframes draw{{from{{stroke-dashoffset:{END}}}}}
@keyframes climb{{0%{{transform:translateY({END - 20}px);opacity:0}}15%,85%{{opacity:1}}100%{{transform:none;opacity:0}}}}
@keyframes pulse{{from{{transform:scale(1);opacity:.8}}to{{transform:scale(2.6);opacity:0}}}}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}.spark,.pulse{{display:none}}}}
"""
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {ROW * len(JOBS)}" width="{W}" '
           f'font-family="-apple-system,Segoe UI,Helvetica,Arial,sans-serif" fill="#8b949e"><style>{css}</style>',
           # drawn from the oldest job upwards
           f'<path class="line" d="M{X} {END}V20" stroke="#8b949e" stroke-opacity=".4" stroke-width="2"/>',
           f'<circle class="spark" cx="{X}" cy="20" r="4" fill="#58a6ff" opacity="0"/>',
           f'<circle class="pulse" cx="{X}" cy="20" r="7" fill="{JOBS[0][3]}" opacity="0"/>']
    for i, (dates, company, what, color) in enumerate(JOBS):
        y = i * ROW + 20
        out.append(f'<g class="e" style="animation-delay:{(len(JOBS) - 1 - i) * STEP:.2f}s">'
                   f'<circle cx="{X}" cy="{y}" r="7" fill="{color}"/>')
        if narrow:  # everything right of the line, description wrapped
            out.append(f'<text x="{X + 20}" y="{y + 6}" font-size="18" font-weight="700" fill="{color}">{company}</text>'
                       f'<text x="{X + 20}" y="{y + 26}" font-size="14">{dates}</text>')
            out.extend(f'<text x="{X + 20}" y="{y + 47 + 19 * n}" font-size="15">{text}</text>'
                       for n, text in enumerate(wrap(what, 40)))
        else:
            out.append(f'<text x="{X - 22}" y="{y + 5}" text-anchor="end" font-size="13">{dates}</text>'
                       f'<text x="{X + 22}" y="{y + 6}" font-size="17" font-weight="700" fill="{color}">{company}</text>'
                       f'<text x="{X + 22}" y="{y + 26}" font-size="14">{what}</text>')
        out.append("</g>")
    with open(path, "w", encoding="utf-8") as f:
        f.write("".join(out) + "</svg>")


render("career.svg", W=720, ROW=62, X=190, narrow=False)
render("career-narrow.svg", W=360, ROW=100, X=14, narrow=True)
