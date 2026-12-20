#!/usr/bin/env python3
"""
Re-layouts yoshi389111/github-profile-3d-contrib's profile-ocean.svg into a well-spaced,
single-frame-matched 920x462 ocean card:
  - Top-left:  Language Donut Chart + Legend (compact 0.62x) with white title below
  - Top-right: Activity Radar Chart (compact 0.56x) + Date Range with white title below
  - Bottom:    3D Contribution Calendar rotated -30 deg horizontally, scaled to 0.47x,
               with white title below
"""
import re
import sys
import xml.etree.ElementTree as ET

SVG_PATH = sys.argv[1] if len(sys.argv) > 1 else "profile-3d-contrib/profile-ocean.svg"
SVG_NS = "http://www.w3.org/2000/svg"
ET.register_namespace("", SVG_NS)


def reformat(path: str) -> None:
    raw = open(path, encoding="utf-8").read()
    root = ET.fromstring(raw)

    if root.attrib.get("data-reformatted") == "ocean-horizontal-v5":
        print("Already reformatted; skipping.")
        return

    if len(root) < 6:
        print(f"Unexpected SVG structure ({len(root)} top-level nodes); skipping.")
        return

    style_el = root[0]
    cal_g = root[2]
    radar_g = root[3]
    donut_g = root[4]
    summary_g = root[5]

    xs, ys = [], []
    for ch in cal_g:
        m = re.search(r"translate\(\s*(-?\d+(?:\.\d+)?)[\s,]+(-?\d+(?:\.\d+)?)\s*\)", ch.attrib.get("transform", ""))
        if m:
            xs.append(float(m.group(1)))
            ys.append(float(m.group(2)))
    cal_cx = (min(xs) + max(xs)) / 2.0 if xs else 600.0
    cal_cy = (min(ys) + max(ys)) / 2.0 if ys else 450.0

    W, H = 920, 462
    new_root = ET.Element(f"{{{SVG_NS}}}svg", {
        "viewBox": f"0 0 {W} {H}",
        "width": str(W),
        "height": str(H),
        "data-reformatted": "ocean-horizontal-v5",
        "role": "img",
        "aria-label": "Jason Pham — Languages, Activity Radar, and Horizontal 3D Contribution Calendar",
    })

    new_root.append(style_el)

    ET.SubElement(new_root, f"{{{SVG_NS}}}rect", {"x": "0", "y": "0", "width": str(W), "height": str(H), "fill": "#06090f"})
    ET.SubElement(new_root, f"{{{SVG_NS}}}line", {"x1": "1", "y1": "0", "x2": "1", "y2": str(H), "stroke": "#1e3a5f", "stroke-width": "1.2"})
    ET.SubElement(new_root, f"{{{SVG_NS}}}line", {"x1": str(W - 1), "y1": "0", "x2": str(W - 1), "y2": str(H), "stroke": "#1e3a5f", "stroke-width": "1.2"})
    ET.SubElement(new_root, f"{{{SVG_NS}}}line", {"x1": "28", "y1": "1", "x2": str(W - 28), "y2": "1", "stroke": "#1e3a5f", "stroke-width": "1", "opacity": "0.55"})

    # 1. TOP-LEFT: Language Donut Chart + Legend (compact 0.62x)
    donut_g.attrib["transform"] = "translate(96, 60) scale(0.62)"
    new_root.append(donut_g)

    # 2. TOP-RIGHT: Activity Radar Chart (compact 0.56x)
    radar_g.attrib["transform"] = "translate(685, 146) scale(0.56)"
    new_root.append(radar_g)

    # 3. Date range cleanly tucked inside top-right corner
    for idx, ch in enumerate(list(summary_g)):
        if idx == 6:
            summary_g.remove(ch)
            ch.attrib["x"] = "892"
            ch.attrib["y"] = "20"
            ch.attrib["text-anchor"] = "end"
            ch.attrib["style"] = "font-size: 11px;"
            new_root.append(ch)

    # 4. BOTTOM: Horizontal 3D Contribution Calendar (0.47x — 30% smaller than 0.67x)
    cal_wrap = ET.SubElement(new_root, f"{{{SVG_NS}}}g", {
        "transform": f"translate(460, 354) scale(0.47) rotate(-30) translate({-cal_cx:.1f}, {-cal_cy:.1f})"
    })
    cal_wrap.append(cal_g)

    # 5. White chart titles underneath each visualization
    title_style = "font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', 'Ubuntu', sans-serif; font-size: 13px; font-weight: 600; fill: #ffffff;"
    for x, y, label in [
        ("250", "256", "Languages"),
        ("685", "256", "Activity Radar"),
        ("460", "426", "3D Contribution Calendar"),
    ]:
        t = ET.SubElement(new_root, f"{{{SVG_NS}}}text", {
            "x": x,
            "y": y,
            "text-anchor": "middle",
            "class": "chart-title",
            "style": title_style,
        })
        t.text = label

    out_xml = ET.tostring(new_root, encoding="unicode")
    with open(path, "w", encoding="utf-8") as f:
        f.write(out_xml)
    print(f"Reformatted {path} -> {W}x{H} (size={len(out_xml)} bytes)")


if __name__ == "__main__":
    reformat(SVG_PATH)
