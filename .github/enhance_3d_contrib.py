#!/usr/bin/env python3
"""Post-processor for github-profile-3d-contrib SVGs.

Upgrades the static/one-shot 3D isometric contribution SVG into a cohesive
Muted Night Pixel / Paper Pixel animated showcase:
- Converts one-shot 3s tower growth into an infinite, smooth cascading 3D wave
  across the 53-week diagonal (starting at full height so static frames stay rich).
- Adds a calm rotating pixel radar sweep on the Activity Radar chart.
- Wraps the canvas in a crisp pixel-notched frame with dot-matrix grid,
  twinkling night pixel stars (dark) / subtle sky accents (light), and cohesive
  monospace typography.
"""

import argparse
import re
import sys
import xml.etree.ElementTree as ET

SVG_NS = "http://www.w3.org/2000/svg"
ET.register_namespace("", SVG_NS)


def tag(name: str) -> str:
    return f"{{{SVG_NS}}}{name}"


def parse_x_from_transform(transform: str) -> float:
    m = re.search(r"translate\(\s*([+-]?\d+(?:\.\d+)?)", transform or "")
    return float(m.group(1)) if m else 640.0


def enhance_svg(input_path: str, output_path: str, theme: str) -> None:
    tree = ET.parse(input_path)
    root = tree.getroot()

    is_dark = theme == "dark"
    p = "c3d" if is_dark else "c3l"

    colors = {
        "bg": "#161821" if is_dark else "#F4F5FA",
        "shadow": "#0B0D14" if is_dark else "#D1D7E7",
        "border": "#313854" if is_dark else "#C1CAE0",
        "bevel": "#414A6E" if is_dark else "#FFFFFF",
        "grid": "#242940" if is_dark else "#D6DCEB",
        "sweep": "#BB9AF7" if is_dark else "#7847BD",
        "accent": "#7DCFFF" if is_dark else "#2E7DE9",
        "star1": "#7DCFFF" if is_dark else "#C8D2EA",
        "star2": "#BB9AF7" if is_dark else "#D4DDF0",
        "star3": "#E0AF68" if is_dark else "#D29922",
    }

    # Ensure responsive scaling while preserving exact 1280x850 viewBox
    root.set("viewBox", "0 0 1280 850")
    root.set("width", "100%")
    if "height" in root.attrib:
        del root.attrib["height"]
    root.set("role", "img")
    root.set("aria-label", "Animated 3D Isometric Contribution Skyline")

    # 1. Upgrade <style> with cohesive monospace font & subtle CSS animations
    style_el = root.find(tag("style"))
    css_text = f"""
    * {{
      font-family: 'JetBrains Mono', 'Cascadia Code', 'Fira Code', 'SFMono-Regular', Consolas, 'Liberation Mono', Menlo, monospace;
    }}
    .{p}-star-a {{ animation: {p}Twinkle 4.2s steps(2, end) infinite; }}
    .{p}-star-b {{ animation: {p}Twinkle 5.4s steps(2, end) 1.3s infinite; }}
    .{p}-star-c {{ animation: {p}Twinkle 3.8s steps(2, end) 0.6s infinite; }}
    @keyframes {p}Twinkle {{
      0%, 100% {{ opacity: 0.85; }}
      50%      {{ opacity: 0.2; }}
    }}
    .{p}-radar-beam {{
      transform-origin: 0px 0px;
      animation: {p}RadarSpin 9s linear infinite;
    }}
    @keyframes {p}RadarSpin {{
      0%   {{ transform: rotate(0deg); }}
      100% {{ transform: rotate(360deg); }}
    }}
    .{p}-radar-poly {{
      animation: {p}RadarPulse 4.6s ease-in-out infinite;
    }}
    @keyframes {p}RadarPulse {{
      0%, 100% {{ opacity: 0.78; }}
      50%      {{ opacity: 0.96; }}
    }}
    .{p}-live-dot {{
      animation: {p}DotBlink 2.6s steps(2, end) infinite;
    }}
    @keyframes {p}DotBlink {{
      0%, 100% {{ opacity: 1; }}
      50%      {{ opacity: 0.3; }}
    }}
    @media (prefers-reduced-motion: reduce) {{
      .{p}-star-a, .{p}-star-b, .{p}-star-c,
      .{p}-radar-beam, .{p}-radar-poly, .{p}-live-dot {{
        animation: none !important;
      }}
    }}
    """
    if style_el is None:
        style_el = ET.Element(tag("style"))
        root.insert(0, style_el)
    style_el.text = css_text

    # 2. Convert one-shot 3D tower growth animations into an infinite cascading 3D wave!
    # Every tower starts at its FULL height (HIGH) so t=0/static renders look majestic,
    # then dips and springs upward in a smooth diagonal wave from back-left to front-right.
    children = list(root)
    towers_group = None
    radar_group = None

    for ch in children:
        if ch.tag == tag("g"):
            tr = ch.get("transform", "")
            if not tr and len(list(ch)) > 100:
                towers_group = ch
            elif "translate(980" in tr:
                radar_group = ch

    updated_anims = 0
    if towers_group is not None:
        # Compute x bounds across all animated towers for smooth wave timing
        xs = []
        for cell in towers_group:
            x = parse_x_from_transform(cell.get("transform", ""))
            xs.append(x)
        x_min = min(xs) if xs else 140.0
        x_max = max(xs) if xs else 1160.0
        x_span = max(1.0, x_max - x_min)

        for cell in towers_group:
            x = parse_x_from_transform(cell.get("transform", ""))
            norm = (x - x_min) / x_span
            # Staggered diagonal wave delay across the 53-week city (0.0s .. 2.4s)
            delay = round(norm * 2.4, 2)

            for anim in cell.iter():
                if anim.tag not in (tag("animate"), tag("animateTransform")):
                    continue
                vals = anim.get("values", "")
                if ";" not in vals:
                    continue
                parts = [v.strip() for v in vals.split(";")]
                if len(parts) < 2:
                    continue
                low_val, high_val = parts[0], parts[-1]

                # Wave cycle (8.5s): hold full -> dip smoothly -> spring back up -> hold full
                anim.set(
                    "values",
                    f"{high_val};{high_val};{low_val};{high_val};{high_val}",
                )
                anim.set("keyTimes", "0;0.05;0.24;0.48;1")
                anim.set("calcMode", "spline")
                anim.set(
                    "keySplines",
                    "0.4 0 0.2 1; 0.45 0 0.55 1; 0.2 0.85 0.25 1; 0 0 1 1",
                )
                anim.set("dur", "8.5s")
                anim.set("begin", f"{delay}s")
                anim.set("repeatCount", "indefinite")
                updated_anims += 1

        # Slight upward shift so front-right isometric corner clears bottom pixel border cleanly
        towers_group.set("transform", "translate(0, -8)")

    # 3. Enhance Activity Radar with rotating scanner beam & breathing polygon
    if radar_group is not None:
        # Add pulse class to filled radar polygon (<path> inside radar_group)
        for sub in radar_group.iter(tag("path")):
            existing_cls = sub.get("class", "")
            sub.set("class", f"{existing_cls} {p}-radar-poly".strip())

        # Insert subtle rotating radar sweep beam behind the radar polygon (native SMIL for Safari/Chrome/Firefox)
        beam_wrap = ET.Element(tag("g"), {"opacity": "0.22"})
        ET.SubElement(
            beam_wrap,
            tag("animateTransform"),
            {
                "attributeName": "transform",
                "type": "rotate",
                "from": "0 0 0",
                "to": "360 0 0",
                "dur": "8s",
                "repeatCount": "indefinite",
            },
        )
        ET.SubElement(
            beam_wrap,
            tag("path"),
            {
                "d": "M 0,0 L 0,-156 A 156,156 0 0,1 110,-110 Z",
                "fill": f"url(#{p}-beam-grad)",
            },
        )
        ET.SubElement(
            beam_wrap,
            tag("line"),
            {
                "x1": "0",
                "y1": "0",
                "x2": "0",
                "y2": "-156",
                "stroke": colors["accent"],
                "stroke-width": "2",
                "opacity": "0.75",
            },
        )
        radar_group.insert(0, beam_wrap)

        # Crisp pulsing center pixel dot on radar origin
        ET.SubElement(
            radar_group,
            tag("rect"),
            {
                "class": f"{p}-live-dot",
                "x": "-3",
                "y": "-3",
                "width": "6",
                "height": "6",
                "fill": colors["accent"],
                "shape-rendering": "crispEdges",
            },
        )

    # 4. Wrap everything inside a crisp pixel-notched frame with dot-matrix grid & sky stars
    defs = ET.Element(tag("defs"))
    pat = ET.SubElement(
        defs,
        tag("pattern"),
        {"id": f"{p}-dot-grid", "width": "24", "height": "24", "patternUnits": "userSpaceOnUse"},
    )
    ET.SubElement(
        pat,
        tag("rect"),
        {"x": "0", "y": "0", "width": "2", "height": "2", "fill": colors["grid"]},
    )

    clip = ET.SubElement(defs, tag("clipPath"), {"id": f"{p}-frame-clip"})
    frame_d = "M 16,6 H 1264 V 10 H 1268 V 14 H 1272 V 834 H 1268 V 838 H 1264 V 842 H 16 V 838 H 12 V 834 H 8 V 14 H 12 V 10 H 16 Z"
    ET.SubElement(clip, tag("path"), {"d": frame_d})

    beam_grad = ET.SubElement(
        defs,
        tag("linearGradient"),
        {"id": f"{p}-beam-grad", "x1": "0%", "y1": "0%", "x2": "100%", "y2": "100%"},
    )
    ET.SubElement(beam_grad, tag("stop"), {"offset": "0%", "stop-color": colors["accent"], "stop-opacity": "0.9"})
    ET.SubElement(beam_grad, tag("stop"), {"offset": "100%", "stop-color": colors["sweep"], "stop-opacity": "0"})

    # Collect existing visual nodes (skip style & original flat background rect)
    existing_visuals = []
    for ch in list(root):
        if ch is style_el:
            continue
        if ch.tag == tag("rect") and ch.get("width") == "1280" and ch.get("height") == "850":
            root.remove(ch)
            continue
        root.remove(ch)
        existing_visuals.append(ch)

    root.insert(0, defs)

    # Hard pixel outer drop shadow
    shadow_d = "M 22,12 H 1270 V 16 H 1274 V 20 H 1278 V 840 H 1274 V 844 H 1270 V 848 H 22 V 844 H 18 V 840 H 14 V 20 H 18 V 16 H 22 Z"
    root.append(
        ET.Element(tag("path"), {"d": shadow_d, "fill": colors["shadow"], "shape-rendering": "crispEdges"})
    )

    # Clipped pixel viewport containing canvas, dot grid, stars, and original 3D content
    viewport = ET.Element(tag("g"), {"clip-path": f"url(#{p}-frame-clip)"})
    ET.SubElement(
        viewport,
        tag("rect"),
        {"x": "8", "y": "6", "width": "1264", "height": "836", "fill": colors["bg"], "shape-rendering": "crispEdges"},
    )
    ET.SubElement(
        viewport,
        tag("rect"),
        {"x": "8", "y": "6", "width": "1264", "height": "836", "fill": f"url(#{p}-dot-grid)"},
    )

    # Quiet pixel stars / ambient sky ticks in upper-left negative space
    sky = ET.SubElement(viewport, tag("g"), {"shape-rendering": "crispEdges"})
    star_specs = [
        (78, 56, f"{p}-star-a", colors["star1"], True),
        (196, 86, f"{p}-star-b", colors["star2"], False),
        (338, 48, f"{p}-star-c", colors["star3"], True),
        (468, 92, f"{p}-star-a", colors["star1"], False),
        (612, 54, f"{p}-star-b", colors["star2"], True),
        (114, 152, f"{p}-star-c", colors["star2"], False),
        (264, 134, f"{p}-star-a", colors["star1"], False),
        (1216, 132, f"{p}-star-b", colors["star1"], False),
    ]
    for sx, sy, cls, col, is_plus in star_specs:
        g_star = ET.SubElement(sky, tag("g"), {"class": cls, "fill": col})
        if is_plus:
            ET.SubElement(g_star, tag("rect"), {"x": str(sx + 2), "y": str(sy), "width": "2", "height": "6"})
            ET.SubElement(g_star, tag("rect"), {"x": str(sx), "y": str(sy + 2), "width": "6", "height": "2"})
        else:
            ET.SubElement(g_star, tag("rect"), {"x": str(sx), "y": str(sy), "width": "3", "height": "3"})

    # Subtle top-left HUD caption
    hud_g = ET.SubElement(viewport, tag("g"))
    ET.SubElement(
        hud_g,
        tag("rect"),
        {
            "class": f"{p}-live-dot",
            "x": "34",
            "y": "30",
            "width": "6",
            "height": "6",
            "fill": colors["accent"],
            "shape-rendering": "crispEdges",
        },
    )
    hud_txt = ET.SubElement(
        hud_g,
        tag("text"),
        {
            "x": "48",
            "y": "37",
            "font-size": "12",
            "fill": "#6E779B" if is_dark else "#7D86A6",
            "letter-spacing": "1.0",
        },
    )
    hud_txt.text = "ISOMETRIC.VOXEL // WAVE ANIMATED"

    for node in existing_visuals:
        viewport.append(node)

    root.append(viewport)

    # Outer pixel-notched border + top highlight bevel
    root.append(
        ET.Element(
            tag("path"),
            {
                "d": frame_d,
                "fill": "none",
                "stroke": colors["border"],
                "stroke-width": "2",
                "shape-rendering": "crispEdges",
            },
        )
    )
    root.append(
        ET.Element(
            tag("rect"),
            {
                "x": "18",
                "y": "8",
                "width": "1244",
                "height": "2",
                "fill": colors["bevel"],
                "opacity": "0.7",
                "shape-rendering": "crispEdges",
            },
        )
    )

    tree.write(output_path, encoding="utf-8", xml_declaration=False)
    print(f"Enhanced {output_path} ({theme}): {updated_anims} 3D animations upgraded to infinite cascading wave.")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--theme", choices=["dark", "light"], required=True)
    args = parser.parse_args()
    enhance_svg(args.input, args.output, args.theme)


if __name__ == "__main__":
    main()
