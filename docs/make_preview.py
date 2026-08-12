#!/usr/bin/env python3
"""Generate docs/preview.svg — an Adwaita-style illustration of LegionCenter's
three pages. This is a hand-built mock (not a screenshot); regenerate with:

    python3 docs/make_preview.py
"""
from __future__ import annotations

import os
from xml.sax.saxutils import escape

# Palette (libadwaita dark)
BG0, BG1 = "#1b1c1f", "#0f1012"
CARD = "#1e1f23"
LIST = "#2b2c31"
DIVIDER = "#ffffff14"
TEXT = "#ffffffe6"
DIM = "#ffffff70"
FAINT = "#ffffff55"
ACCENT = "#3584e4"
HEADER = "#26272b"
TOGGLE_OFF = "#55565c"

CARD_W, CARD_H = 340, 600
CARD_Y = 54
CARDS_X = [30, 400, 770]
PX = 18            # inner horizontal padding
ROW_H = 46

svg: list[str] = []


def t(x, y, s, *, size=13, fill=TEXT, anchor="start", weight="400", spacing=None):
    ls = f' letter-spacing="{spacing}"' if spacing else ""
    return (
        f'<text x="{x}" y="{y}" font-family="Cantarell, Inter, sans-serif" '
        f'font-size="{size}" font-weight="{weight}" fill="{fill}" '
        f'text-anchor="{anchor}"{ls}>{escape(s)}</text>'
    )


def toggle(x, y, on):
    fill = ACCENT if on else TOGGLE_OFF
    knob = 28 if on else 12
    return (
        f'<g transform="translate({x},{y})">'
        f'<rect width="40" height="24" rx="12" fill="{fill}"/>'
        f'<circle cx="{knob}" cy="12" r="9" fill="#ffffff"/></g>'
    )


def chip(x, y, color):
    return f'<rect x="{x}" y="{y}" width="28" height="18" rx="5" fill="{color}"/>'


def card(x0, active_tab, body_fn):
    parts = [f'<g transform="translate({x0},{CARD_Y})">']
    # card + header
    parts.append(
        f'<rect width="{CARD_W}" height="{CARD_H}" rx="16" fill="{CARD}" '
        f'stroke="#000000" stroke-opacity="0.45"/>'
    )
    parts.append(f'<path d="M0 16 A16 16 0 0 1 16 0 H324 A16 16 0 0 1 340 16 V48 H0 Z" fill="{HEADER}"/>')
    parts.append(f'<line x1="0" y1="48" x2="{CARD_W}" y2="48" stroke="#000000" stroke-opacity="0.3"/>')
    # tabs
    tabs = [("Power", 58), ("Keyboard", 170), ("System", 285)]
    for name, cx in tabs:
        is_active = name == active_tab
        parts.append(t(cx, 30, name, size=12, anchor="middle",
                       fill=TEXT if is_active else DIM,
                       weight="700" if is_active else "400"))
        if is_active:
            w = len(name) * 6.6
            parts.append(f'<rect x="{cx - w/2}" y="40" width="{w}" height="3" rx="1.5" fill="{ACCENT}"/>')
    parts.extend(body_fn())
    parts.append("</g>")
    svg.extend(parts)


def group_label(y, s):
    return [t(PX, y, s, size=10, fill=FAINT, weight="700", spacing="0.8")]


def listbox(y, rows):
    """rows: list of dicts describing each row. Returns (svg_parts, next_y)."""
    h = ROW_H * len(rows)
    parts = [f'<rect x="{PX}" y="{y}" width="{CARD_W - 2*PX}" height="{h}" rx="12" fill="{LIST}"/>']
    for i, r in enumerate(rows):
        ry = y + i * ROW_H
        if i > 0:
            parts.append(f'<line x1="{PX+14}" y1="{ry}" x2="{CARD_W-PX-14}" y2="{ry}" stroke="{DIVIDER}"/>')
        if r.get("subtitle"):
            parts.append(t(PX + 16, ry + 20, r["title"], size=13))
            parts.append(t(PX + 16, ry + 34, r["subtitle"], size=10.5, fill=DIM))
        else:
            parts.append(t(PX + 16, ry + 28, r["title"], size=13))
        kind = r.get("control")
        cx_right = CARD_W - PX - 16
        if kind == "toggle":
            parts.append(toggle(CARD_W - PX - 14 - 40, ry + 11, r["on"]))
        elif kind == "combo":
            parts.append(t(cx_right, ry + 28, r["value"] + "  ▾", size=12, fill="#ffffffb0", anchor="end"))
        elif kind == "chip":
            parts.append(chip(CARD_W - PX - 14 - 28, ry + 14, r["color"]))
    return parts, y + h


# ---- Card 1: Power ----------------------------------------------------------
def power_body():
    p = []
    p += group_label(72, "PERFORMANCE MODE")
    box, y = listbox(80, [
        {"title": "Profile", "control": "combo", "value": "Performance"},
    ])
    p += box
    p += group_label(y + 22, "BATTERY")
    box, y = listbox(y + 30, [
        {"title": "Battery conservation mode", "subtitle": "Caps charging at ~60%",
         "control": "toggle", "on": True},
        {"title": "Charge", "subtitle": "72%  ·  Not charging"},
    ])
    p += box
    p += group_label(y + 22, "FAN")
    box, y = listbox(y + 30, [
        {"title": "Fan mode", "control": "combo", "value": "Auto / Normal"},
    ])
    p += box
    return p


# ---- Card 2: Keyboard -------------------------------------------------------
def keyboard_body():
    p = []
    p += group_label(72, "LIGHTING")
    box, y = listbox(80, [
        {"title": "Effect", "control": "combo", "value": "Static"},
        {"title": "Brightness", "control": "combo", "value": "High"},
        {"title": "Speed", "control": "combo", "value": "1"},
    ])
    p += box
    p += group_label(y + 22, "ZONE COLORS")
    box, y = listbox(y + 30, [
        {"title": "Link all zones", "control": "toggle", "on": False},
        {"title": "Zone 1 (left)", "control": "chip", "color": "#ff3b3b"},
        {"title": "Zone 2", "control": "chip", "color": "#37d67a"},
        {"title": "Zone 3", "control": "chip", "color": "#2f88ff"},
        {"title": "Zone 4 (right)", "control": "chip", "color": "#f5c518"},
    ])
    p += box
    by = y + 26
    bw, gap = 108, 14
    x0 = (CARD_W - (bw * 2 + gap)) / 2
    p.append(f'<rect x="{x0}" y="{by}" width="{bw}" height="34" rx="17" fill="{ACCENT}"/>')
    p.append(t(x0 + bw/2, by + 22, "Apply", size=13, anchor="middle", fill="#ffffff", weight="700"))
    p.append(f'<rect x="{x0+bw+gap}" y="{by}" width="{bw}" height="34" rx="17" fill="#ffffff1a"/>')
    p.append(t(x0 + bw + gap + bw/2, by + 22, "Turn off", size=13, anchor="middle", fill=TEXT))
    return p


# ---- Card 3: System ---------------------------------------------------------
def system_body():
    p = []
    p += group_label(72, "KEYBOARD AND PORTS")
    box, _ = listbox(80, [
        {"title": "Fn lock", "control": "toggle", "on": True},
        {"title": "Always-on USB charging", "control": "toggle", "on": False},
        {"title": "Camera power", "control": "toggle", "on": True},
        {"title": "Fn-lock indicator LED", "control": "toggle", "on": True},
    ])
    p += box
    return p


def build() -> str:
    W, H = 1140, 690
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" '
        f'viewBox="0 0 {W} {H}" role="img" '
        f'aria-label="LegionCenter interface preview: Power, Keyboard and System pages">',
        '<defs><linearGradient id="bg" x1="0" y1="0" x2="0" y2="1">'
        f'<stop offset="0" stop-color="{BG0}"/><stop offset="1" stop-color="{BG1}"/>'
        '</linearGradient></defs>',
        f'<rect width="{W}" height="{H}" fill="url(#bg)"/>',
        t(30, 34, "LegionCenter", size=17, fill="#ffffff", weight="800"),
        t(160, 34, "—  Lenovo Legion control center for Linux", size=13, fill=DIM),
    ]
    svg.clear()
    card(CARDS_X[0], "Power", power_body)
    card(CARDS_X[1], "Keyboard", keyboard_body)
    card(CARDS_X[2], "System", system_body)
    out.extend(svg)
    out.append("</svg>")
    return "\n".join(out)


if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    path = os.path.join(here, "preview.svg")
    with open(path, "w") as fh:
        fh.write(build())
    print("wrote", path)
