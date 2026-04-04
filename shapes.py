"""Drawing helpers: gradient bg, shadow, glow, neon strip, dividers."""

from PIL import Image, ImageDraw, ImageFilter
from utils import hex_to_rgb, hex_to_rgba, lerp_color, draw_rounded_rect, measure_text
from styles import COLORS, SHADOW_OFFSET, SHADOW_BLUR_RADIUS, CORNER_RADIUS, NEON_STRIP_HEIGHT


def draw_gradient_bg(img, c_top_hex, c_mid_hex, c_bottom_hex):
    """Fill *img* with a 3-stop vertical gradient."""
    w, h = img.size
    c1 = hex_to_rgb(c_top_hex)
    c2 = hex_to_rgb(c_mid_hex)
    c3 = hex_to_rgb(c_bottom_hex)
    mid = h // 2
    pixels = img.load()
    for y in range(h):
        if y <= mid:
            t = y / max(mid, 1)
            c = lerp_color(c1, c2, t)
        else:
            t = (y - mid) / max(h - mid - 1, 1)
            c = lerp_color(c2, c3, t)
        for x in range(w):
            pixels[x, y] = (*c, 255)


def draw_card_shadow(canvas, card_rect, radius=CORNER_RADIUS):
    x0, y0, x1, y1 = card_rect
    pad = SHADOW_BLUR_RADIUS * 2
    sw = x1 - x0 + pad
    sh = y1 - y0 + pad
    shadow = Image.new("RGBA", (sw, sh), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shadow)
    sd.rounded_rectangle(
        (SHADOW_BLUR_RADIUS, SHADOW_BLUR_RADIUS,
         sw - SHADOW_BLUR_RADIUS, sh - SHADOW_BLUR_RADIUS),
        radius=radius, fill=COLORS['shadow'],
    )
    shadow = shadow.filter(ImageFilter.GaussianBlur(SHADOW_BLUR_RADIUS))
    canvas.paste(
        shadow,
        (x0 - SHADOW_BLUR_RADIUS + SHADOW_OFFSET,
         y0 - SHADOW_BLUR_RADIUS + SHADOW_OFFSET),
        shadow,
    )


def _is_emoji_char(ch):
    import re
    return bool(re.match(
        "[\U0001F300-\U0001FAFF\u2600-\u27BF\uFE00-\uFEFF\u2700-\u27BF"
        "\u2300-\u23FF\u2B50\u2B55\u2705\u2714\u2716\u274C\u274E"
        "\u2753-\u2757\u2763\u2764\u200D\u25AA-\u25FE]", ch))


def _draw_text_emoji_aware(draw_ctx, xy, text, font, emoji_font, fill):
    """Draw text char-by-char, switching to emoji_font for emoji."""
    x, y = xy
    for ch in text:
        if _is_emoji_char(ch) and emoji_font:
            draw_ctx.text((x, y), ch, font=emoji_font, fill=fill)
            x += measure_text(ch, emoji_font)[0]
        else:
            draw_ctx.text((x, y), ch, font=font, fill=fill)
            x += measure_text(ch, font)[0]


def draw_glow_text(draw, img, xy, text, font, fill_hex, glow_hex,
                   glow_radius=10, glow_alpha=100, emoji_font=None):
    """Draw text with a colored glow behind it. Supports emoji via emoji_font."""
    x, y = xy
    # Measure total width accounting for emoji font
    tw = 0
    for ch in text:
        if _is_emoji_char(ch) and emoji_font:
            tw += measure_text(ch, emoji_font)[0]
        else:
            tw += measure_text(ch, font)[0]
    th = measure_text("Ay", font)[1]

    # Glow pass — skip emoji chars (blur destroys small glyphs)
    pad = glow_radius * 3
    glow_img = Image.new("RGBA", (tw + pad * 2, th + pad * 2), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow_img)
    gc = hex_to_rgb(glow_hex)
    gx = pad
    for ch in text:
        if _is_emoji_char(ch) and emoji_font:
            gx += measure_text(ch, emoji_font)[0]
        else:
            gd.text((gx, pad), ch, font=font, fill=(*gc, glow_alpha))
            gx += measure_text(ch, font)[0]
    glow_img = glow_img.filter(ImageFilter.GaussianBlur(glow_radius))
    img.paste(glow_img, (x - pad, y - pad), glow_img)
    # Sharp text on top (with emoji)
    draw2 = ImageDraw.Draw(img)
    _draw_text_emoji_aware(draw2, xy, text, font, emoji_font, hex_to_rgb(fill_hex))


def draw_divider(draw, img, y, x_start, x_end):
    """Thin horizontal divider line — alpha composited."""
    overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(overlay).line((x_start, y, x_end, y),
                                 fill=COLORS['divider'], width=1)
    img.alpha_composite(overlay)


def draw_accent_border(draw, img, xy, accent_hex, height, radius=4):
    """Vertical accent bar (rounded) with large bright glow."""
    x, y = xy
    from styles import ACCENT_BORDER_WIDTH
    w = ACCENT_BORDER_WIDTH
    ac = hex_to_rgb(accent_hex)

    # Glow — 3 layers: wide soft, medium, tight bright
    glow_pad = 100
    gw = w + glow_pad * 2
    gh = height + glow_pad * 2

    # Layer 1: wide soft ambient glow
    g1 = Image.new("RGBA", (gw, gh), (0, 0, 0, 0))
    ImageDraw.Draw(g1).rounded_rectangle(
        (glow_pad - 10, glow_pad, glow_pad + w + 10, glow_pad + height),
        radius=radius, fill=(*ac, 255))
    g1 = g1.filter(ImageFilter.GaussianBlur(45))
    img.alpha_composite(g1, (x - glow_pad, y - glow_pad))

    # Layer 2: medium glow
    g2 = Image.new("RGBA", (gw, gh), (0, 0, 0, 0))
    ImageDraw.Draw(g2).rounded_rectangle(
        (glow_pad - 6, glow_pad, glow_pad + w + 6, glow_pad + height),
        radius=radius, fill=(*ac, 255))
    g2 = g2.filter(ImageFilter.GaussianBlur(20))
    img.alpha_composite(g2, (x - glow_pad, y - glow_pad))

    # Layer 3: tight hot core
    g3 = Image.new("RGBA", (gw, gh), (0, 0, 0, 0))
    ImageDraw.Draw(g3).rounded_rectangle(
        (glow_pad - 3, glow_pad, glow_pad + w + 3, glow_pad + height),
        radius=radius, fill=(*ac, 230))
    g3 = g3.filter(ImageFilter.GaussianBlur(8))
    img.alpha_composite(g3, (x - glow_pad, y - glow_pad))

    # Sharp bar on top
    draw2 = ImageDraw.Draw(img)
    draw2.rounded_rectangle(
        (x, y, x + w, y + height),
        radius=radius, fill=(*ac, 255))


def draw_neon_strip(draw, img, y, x_start, x_end, height=NEON_STRIP_HEIGHT):
    """Horizontal gradient neon strip at bottom of card."""
    c1 = hex_to_rgb(COLORS['neon_start'])
    c2 = hex_to_rgb(COLORS['neon_mid'])
    c3 = hex_to_rgb(COLORS['neon_end'])
    total = x_end - x_start
    mid = total // 2
    for dx in range(total):
        if dx <= mid:
            t = dx / max(mid, 1)
            c = lerp_color(c1, c2, t)
        else:
            t = (dx - mid) / max(total - mid - 1, 1)
            c = lerp_color(c2, c3, t)
        x = x_start + dx
        for dy in range(height):
            draw.point((x, y + dy), fill=(*c, 255))


def draw_label_badge(draw, xy, text, font, accent_hex, radius=8, pad_x=14, pad_y=6):
    """Draw a section label with accent color. Returns bounding box."""
    tw, th = measure_text(text, font)
    x0, y0 = xy
    x1 = x0 + tw + pad_x * 2
    y1 = y0 + th + pad_y * 2
    # Subtle background
    bg = (*hex_to_rgb(accent_hex), 25)  # very transparent
    draw_rounded_rect(draw, (x0, y0, x1, y1), radius, fill=bg)
    draw.text((x0 + pad_x, y0 + pad_y), text, font=font, fill=hex_to_rgb(accent_hex))
    return x0, y0, x1, y1
