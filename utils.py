"""Utility functions: word wrapping, color helpers, text measurement."""

from PIL import ImageDraw, Image


def hex_to_rgb(hex_color):
    """Convert '#RRGGBB' to (R, G, B)."""
    h = hex_color.lstrip('#')
    return tuple(int(h[i:i+2], 16) for i in (0, 2, 4))


def hex_to_rgba(hex_color, alpha=255):
    r, g, b = hex_to_rgb(hex_color)
    return (r, g, b, alpha)


def word_wrap(text, font, max_width):
    """Wrap *text* into lines that fit within *max_width* pixels.

    Returns a list of strings (lines).
    """
    if not text.strip():
        return [""]

    tmp = Image.new("RGB", (1, 1))
    draw = ImageDraw.Draw(tmp)

    lines = []
    for paragraph in text.split('\n'):
        if not paragraph.strip():
            lines.append("")
            continue
        words = paragraph.split(' ')
        current = ""
        for word in words:
            test = f"{current} {word}".strip() if current else word
            bbox = draw.textbbox((0, 0), test, font=font)
            w = bbox[2] - bbox[0]
            if w <= max_width:
                current = test
            else:
                if current:
                    lines.append(current)
                # If a single word is wider than max_width, keep it anyway
                current = word
        if current:
            lines.append(current)
    return lines if lines else [""]


def measure_text(text, font):
    """Return (width, height) of a single-line string."""
    tmp = Image.new("RGB", (1, 1))
    draw = ImageDraw.Draw(tmp)
    bbox = draw.textbbox((0, 0), text, font=font)
    return bbox[2] - bbox[0], bbox[3] - bbox[1]


def measure_wrapped(text, font, max_width, line_spacing=6):
    """Return total (width, height) for word-wrapped text."""
    lines = word_wrap(text, font, max_width)
    if not lines:
        return 0, 0
    total_h = 0
    max_w = 0
    for i, line in enumerate(lines):
        w, h = measure_text(line, font) if line else (0, measure_text("Ay", font)[1])
        max_w = max(max_w, w)
        total_h += h
        if i < len(lines) - 1:
            total_h += line_spacing
    return max_w, total_h


def draw_rounded_rect(draw, xy, radius, fill=None, outline=None, width=1):
    """Draw a rounded rectangle on *draw* (RGBA-safe)."""
    x0, y0, x1, y1 = xy
    r = min(radius, (x1 - x0) // 2, (y1 - y0) // 2)
    draw.rounded_rectangle(xy, radius=r, fill=fill, outline=outline, width=width)


def lerp_color(c1, c2, t):
    """Linearly interpolate between two RGB tuples."""
    return tuple(int(a + (b - a) * t) for a, b in zip(c1, c2))
