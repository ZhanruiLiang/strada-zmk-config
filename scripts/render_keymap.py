#!/usr/bin/env python3
"""Render the stock Strada layers from the shield's keymap and physical layout."""

from pathlib import Path
from html import escape
import math
import re

ROOT = Path(__file__).resolve().parents[1]
SHIELD = ROOT / "boards/shields/strada_rev1"
OUT = ROOT / "docs"

KEY_NAMES = {
    "GRAVE": "`", "MINUS": "-", "EQUAL": "=", "LBKT": "[", "RBKT": "]",
    "BSLH": "\\", "FSLH": "/", "SQT": "'", "SEMI": ";", "DOT": ".", "COMMA": ",",
    "LCTRL": "Ctrl", "LGUI": "Win", "LALT": "Alt", "TAB": "Tab", "INS": "Ins",
    "PG_UP": "PgUp", "PG_DN": "PgDn", "BSPC": "Backspace", "DEL": "Del",
    "ENTER": "Enter", "SPACE": "Space", "HOME": "Home", "END": "End",
    "UP": "↑", "DOWN": "↓", "LEFT": "←", "RIGHT": "→", "ESC": "Esc",
    "PRINTSCREEN": "PrtSc", "LPAR": "(", "RPAR": ")", "LSHIFT": "LShift", "RSHIFT": "RShift",
}


def key_name(code):
    if re.fullmatch(r"N[0-9]", code):
        return code[1:]
    if re.fullmatch(r"KP_N[0-9]", code):
        return code[-1]
    return KEY_NAMES.get(code, code)


def describe(binding):
    words = binding.split()
    match words:
        case ["&kp", code]:
            return [key_name(code)], "normal"
        case ["&mt", hold, tap]:
            return [key_name(tap), "Hold " + key_name(hold)], "dual"
        case ["&lt", "1", tap]:
            return [key_name(tap), "Hold Fn"], "dual"
        case ["&mo", "1"]:
            return ["Fn"], "dual"
        case ["&bt", "BT_SEL", slot]:
            return ["BT " + str(int(slot) + 1)], "bluetooth"
        case ["&bt", "BT_CLR"]:
            return ["BT", "Clear"], "bluetooth"
        case ["&bootloader"]:
            return ["Boot"], "boot"
        case ["&studio_unlock"]:
            return ["Studio", "Unlock"], "special"
        case _:
            raise ValueError(f"Unknown binding: {binding}")


def load():
    physical = (SHIELD / "strada_rev1.dtsi").read_text(encoding="utf-8")
    keymap = (SHIELD / "strada_rev1.keymap").read_text(encoding="utf-8")
    keys = {}
    for match in re.finditer(r"<&key_physical_attrs\s+(\d+\s+\d+\s+\d+\s+\d+\s+\(?-?\d+\)?\s+\d+\s+\d+)>\s*/\*\s*([LR]\d+)\s*\*/", physical):
        numbers = [int(n) for n in re.findall(r"-?\d+", match[1])]
        keys[match[2]] = numbers
    layers = []
    for match in re.finditer(r"layer_\d+\s*\{.*?bindings\s*=\s*<(.*?)>;", keymap, re.S):
        layers.append({pos: binding.strip() for binding, pos in re.findall(r"(&[^\n]+?)\s*/\*\s*([LR]\d+)", match[1])})
    if len(keys) != 68 or len(layers) != 2 or any(set(layer) != set(keys) for layer in layers):
        raise ValueError("Expected 68 matching physical positions on both layers")
    return keys, layers


PALETTE = {
    "normal": ("#ffffff", "#8b9bab", "#172b3d"),
    "dual": ("#e1edfc", "#6089c4", "#193e73"),
    "bluetooth": ("#dceefa", "#4784a9", "#144b70"),
    "boot": ("#ffe6db", "#ce7544", "#824019"),
    "special": ("#e7e3fa", "#8874bd", "#493478"),
    "inherited": ("#edf0f3", "#c8d0d8", "#687583"),
}


def bounds(keys):
    points = []
    for w, h, x, y, rot, rx, ry in keys.values():
        a = math.radians(rot / 100)
        for xx, yy in [(x, y), (x+w, y), (x, y+h), (x+w, y+h)]:
            dx, dy = xx-rx, yy-ry
            points.append((rx + dx*math.cos(a) - dy*math.sin(a), ry + dx*math.sin(a) + dy*math.cos(a)))
    return min(x for x,y in points), min(y for x,y in points), max(x for x,y in points), max(y for x,y in points)


def render(keys, layers, index):
    left, top, right, bottom = bounds(keys)
    pad = 24
    x, y, w, h = left-pad, top-pad, right-left+2*pad, bottom-top+2*pad
    title = ["Strada base layer", "Strada Fn layer"][index]
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{x:.2f} {y:.2f} {w:.2f} {h:.2f}" width="1200" height="{round(1200*h/w)}" role="img" aria-labelledby="title">',
           f'<title id="title">{title} — 68 keys</title>',
           f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" rx="18" fill="#f7f9fb"/>',
           '<g font-family="Arial, Helvetica, sans-serif" text-anchor="middle">']
    for pos, (kw, kh, kx, ky, rot, rx, ry) in keys.items():
        binding = layers[index][pos]
        inherited = binding == "&trans"
        labels, kind = describe(layers[0][pos] if inherited else binding)
        fill, stroke, ink = PALETTE["inherited" if inherited else kind]
        cx, cy = kx+kw/2, ky+kh/2
        svg.append(f'<g id="{pos}" transform="rotate({rot/100:.2f} {rx} {ry})">')
        svg.append(f'<title>{escape(pos + ": " + binding + (" (base: " + layers[0][pos] + ")" if inherited else ""))}</title>')
        svg.append(f'<rect x="{kx+3}" y="{ky+3}" width="{kw-6}" height="{kh-6}" rx="12" fill="{fill}" stroke="{stroke}" stroke-width="2.5"/>')
        svg.append(f'<rect x="{kx+9}" y="{ky+9}" width="{kw-18}" height="{kh-18}" rx="8" fill="none" stroke="{stroke}" stroke-opacity="0.22" stroke-width="1.5"/>')
        for i, label in enumerate(labels):
            preferred = 32 if i == 0 else 20
            size = min(preferred, (kw-22)/max(1, len(label)*0.57))
            baseline = cy+size*0.34 if len(labels) == 1 else (cy-5 if i == 0 else cy+25)
            weight = 600 if i == 0 else 400
            svg.append(f'<text x="{cx}" y="{baseline:.2f}" font-size="{size:.2f}" font-weight="{weight}" fill="{ink}">{escape(label)}</text>')
        svg.append('</g>')
    svg.extend(['</g>', '</svg>'])
    return '\n'.join(svg) + '\n'


if __name__ == "__main__":
    keys, layers = load()
    OUT.mkdir(exist_ok=True)
    for i, name in enumerate(["base", "fn"]):
        path = OUT / f"keymap-{name}.svg"
        path.write_text(render(keys, layers, i), encoding="utf-8")
        print(f"Rendered {len(keys)} keys: {path.relative_to(ROOT)}")
