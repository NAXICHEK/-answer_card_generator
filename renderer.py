"""Render a parsed Card into a dark-themed PIL Image.

Two-pass: first draw on oversized canvas to measure height, then
composite onto properly-sized card with gradient bg, shadow, glow, neon strip.
"""

from PIL import Image, ImageDraw, ImageFilter

from parser import Card, CodeBlock, RichSpan, Section
from styles import (
    COLORS, CARD_WIDTH, PADDING_X, PADDING_TOP, PADDING_BOTTOM,
    SECTION_MARGIN, HEADER_PADDING_Y, CODE_PADDING, CODE_LINE_NUM_WIDTH,
    CORNER_RADIUS, LABEL_PADDING_X, LABEL_PADDING_Y, LABEL_RADIUS,
    ACCENT_BORDER_WIDTH, RESULT_PADDING, LINE_SPACING, NEON_STRIP_HEIGHT,
    get_font, get_section_style,
    HEADER_FONT_SIZE, CODE_FONT_SIZE, BODY_FONT_SIZE, LABEL_FONT_SIZE,
)
from utils import hex_to_rgb, hex_to_rgba, measure_text, word_wrap, draw_rounded_rect
from shapes import (
    draw_gradient_bg, draw_card_shadow, draw_glow_text, draw_divider,
    draw_accent_border, draw_neon_strip, draw_label_badge,
)
from code_highlighter import highlight_line

import re

_EMOJI_RE = re.compile(
    "["
    "\U0001F300-\U0001FAFF"
    "\u2600-\u27BF"
    "\uFE00-\uFEFF"
    "\u2700-\u27BF"
    "\u2300-\u23FF"
    "\u2B50\u2B55\u2705\u2714\u2716\u274C\u274E"
    "\u2753-\u2757"
    "\u2763\u2764"
    "\u200D"
    "\u25AA-\u25FE"
    "]"
)


def _is_emoji(ch):
    return bool(_EMOJI_RE.match(ch))


def _content_width(card_width, padding_x):
    return card_width - padding_x * 2


def _text_area_width(card_width, padding_x):
    return _content_width(card_width, padding_x) - ACCENT_BORDER_WIDTH - 16


# ── Style-aware word wrap ────────────────────────────────────────────────

def _rich_word_wrap(chars, max_width):
    """Wrap [(char, style, font), ...] into lines respecting actual char widths."""
    lines = []
    current_line = []
    current_w = 0
    i = 0
    while i < len(chars):
        word, word_w = [], 0
        while i < len(chars) and chars[i][0] != ' ':
            cw = measure_text(chars[i][0], chars[i][2])[0]
            word.append(chars[i])
            word_w += cw
            i += 1
        space, space_w = [], 0
        while i < len(chars) and chars[i][0] == ' ':
            cw = measure_text(chars[i][0], chars[i][2])[0]
            space.append(chars[i])
            space_w += cw
            i += 1
        if not current_line:
            current_line.extend(word)
            current_w = word_w
            if space and i < len(chars):
                current_line.extend(space)
                current_w += space_w
        elif current_w + word_w <= max_width:
            current_line.extend(word)
            current_w += word_w
            if space and i < len(chars):
                current_line.extend(space)
                current_w += space_w
        else:
            while current_line and current_line[-1][0] == ' ':
                current_line.pop()
            lines.append(current_line)
            current_line = list(word)
            current_w = word_w
            if space and i < len(chars):
                current_line.extend(space)
                current_w += space_w
    if current_line:
        while current_line and current_line[-1][0] == ' ':
            current_line.pop()
        lines.append(current_line)
    return lines if lines else [[]]


# ── Rich text drawing ────────────────────────────────────────────────────

def _draw_rich_text(draw, img, x, y, spans, font_regular, font_bold, font_mono_inline, max_width):
    """Draw rich-text with style-aware wrap. Returns (new_y, draw)."""
    font_map = {'plain': font_regular, 'bold': font_bold, 'code': font_mono_inline}
    chars = []
    for s in spans:
        style = 'bold' if s.bold else ('code' if s.code else 'plain')
        for ch in s.text:
            chars.append((ch, style, font_map[style]))

    wrapped = _rich_word_wrap(chars, max_width)
    line_h = measure_text("Ay", font_regular)[1]

    ascent_r = font_regular.getmetrics()[0]
    ascent_b = font_bold.getmetrics()[0]
    ascent_m = font_mono_inline.getmetrics()[0]
    dy_map = {'plain': 0, 'bold': ascent_r - ascent_b, 'code': ascent_r - ascent_m}
    mono_h = measure_text("Ay", font_mono_inline)[1]

    color_map = {
        'plain': hex_to_rgb(COLORS['body_text']),
        'bold': hex_to_rgb(COLORS['bold_text']),
        'code': hex_to_rgb(COLORS['inline_code_text']),
    }

    for line_chars in wrapped:
        # Inline code backgrounds — alpha composited
        has_code = any(s == 'code' for _, s, _ in line_chars)
        if has_code:
            overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
            ov_draw = ImageDraw.Draw(overlay)
            cx = x
            for ch, style, font in line_chars:
                cw = measure_text(ch, font)[0]
                if style == 'code':
                    ov_draw.rectangle(
                        (cx - 2, y + dy_map['code'] - 2,
                         cx + cw + 2, y + dy_map['code'] + mono_h + 2),
                        fill=COLORS['inline_code_bg'])
                cx += cw
            img.alpha_composite(overlay)
            draw = ImageDraw.Draw(img)
        # Text
        cx = x
        for ch, style, font in line_chars:
            draw.text((cx, y + dy_map[style]), ch, font=font, fill=color_map[style])
            cx += measure_text(ch, font)[0]
        y += line_h + LINE_SPACING
    return y, draw


def _measure_rich_spans(spans, font_regular, font_bold, font_mono_inline, max_width):
    font_map = {'plain': font_regular, 'bold': font_bold, 'code': font_mono_inline}
    chars = []
    for s in spans:
        style = 'bold' if s.bold else ('code' if s.code else 'plain')
        for ch in s.text:
            chars.append((ch, style, font_map[style]))
    wrapped = _rich_word_wrap(chars, max_width)
    line_h = measure_text("Ay", font_regular)[1]
    return len(wrapped) * (line_h + LINE_SPACING)


# ── Code block ───────────────────────────────────────────────────────────

def _code_block_height(block, font_mono):
    line_h = measure_text("Ay", font_mono)[1]
    return CODE_PADDING * 2 + len(block.lines) * (line_h + 4) + 8


def _draw_code_block(draw, img, x, y, block, block_width, accent_hex="#6366F1"):
    font_mono = get_font("mono", CODE_FONT_SIZE)
    line_h = measure_text("Ay", font_mono)[1]
    bh = _code_block_height(block, font_mono)

    # Dark background with border — alpha composited
    cb_overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    cb_od = ImageDraw.Draw(cb_overlay)
    draw_rounded_rect(cb_od, (x, y, x + block_width, y + bh), 10,
                      fill=hex_to_rgba(COLORS['code_bg']))
    draw_rounded_rect(cb_od, (x, y, x + block_width, y + bh), 10,
                      outline=COLORS['code_border'], width=1)
    ln_x = x + CODE_LINE_NUM_WIDTH
    cb_od.line((ln_x, y + CODE_PADDING - 2, ln_x, y + bh - CODE_PADDING + 2),
               fill=COLORS['line_num_border'], width=1)
    img.alpha_composite(cb_overlay)
    draw = ImageDraw.Draw(img)

    # Line number separator
    ln_x = x + CODE_LINE_NUM_WIDTH

    cy = y + CODE_PADDING
    for idx, (code_text, highlighted) in enumerate(block.lines):
        if highlighted:
            # Alpha-composited highlight
            hl = Image.new("RGBA", img.size, (0, 0, 0, 0))
            hd = ImageDraw.Draw(hl)
            hd.rectangle(
                (x + 2, cy - 2, x + block_width - 2, cy + line_h + 2),
                fill=(74, 222, 128, 25),
            )
            img.alpha_composite(hl)
            draw = ImageDraw.Draw(img)

        # Line number
        ln_str = str(idx + 1)
        ln_w = measure_text(ln_str, font_mono)[0]
        draw.text((ln_x - ln_w - 8, cy), ln_str, font=font_mono,
                  fill=hex_to_rgb(COLORS['line_numbers']))

        # Syntax highlighted code
        spans = highlight_line(code_text, block.language)
        cx = ln_x + 12
        for text, color_hex in spans:
            if highlighted and color_hex == '#5C6370':
                color_hex = '#4ADE80'
            draw.text((cx, cy), text, font=font_mono, fill=hex_to_rgb(color_hex))
            cx += measure_text(text, font_mono)[0]

        cy += line_h + 4

    return y + bh + 10


# ── Section block with accent border ────────────────────────────────────

def _draw_section_block(draw, img, x, y, section, block_width, fonts):
    """Draw a section with accent border on left. Returns new y."""
    style = get_section_style(section.label)
    accent = style['accent']
    block_bg = style['bg']
    block_border = style['border']
    font_label, font_body, font_bold, font_mono_inline = fonts

    inner_x = x + ACCENT_BORDER_WIDTH + 16
    inner_w = block_width - ACCENT_BORDER_WIDTH - 16

    # Measure content height first
    content_h = 0
    if section.label:
        _, lh = measure_text(section.label, font_label)
        content_h += lh + 14
    for item in section.paragraphs:
        if isinstance(item, CodeBlock):
            font_mono = get_font("mono", CODE_FONT_SIZE)
            content_h += _code_block_height(item, font_mono) + 10
        elif isinstance(item, list):
            content_h += _measure_rich_spans(item, font_body, font_bold, font_mono_inline, inner_w)
    content_h += 16  # padding

    # Block background — draw on overlay for proper alpha blending
    overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ov_draw = ImageDraw.Draw(overlay)
    draw_rounded_rect(ov_draw, (x, y, x + block_width, y + content_h), CORNER_RADIUS,
                      fill=block_bg)
    draw_rounded_rect(ov_draw, (x, y, x + block_width, y + content_h), CORNER_RADIUS,
                      outline=block_border, width=1)
    img.alpha_composite(overlay)
    # Refresh draw object after composite
    draw = ImageDraw.Draw(img)

    # Accent border left (inside block, rounded, with glow)
    draw_accent_border(draw, img, (x + 6, y + 6), accent, content_h - 12)
    draw = ImageDraw.Draw(img)  # refresh after composite

    ty = y + 8

    # Label
    if section.label:
        draw.text((inner_x, ty), section.label, font=font_label,
                  fill=hex_to_rgb(accent))
        _, lh = measure_text(section.label, font_label)
        ty += lh + 14

    # Content
    for item in section.paragraphs:
        if isinstance(item, CodeBlock):
            ty = _draw_code_block(draw, img, inner_x, ty, item, inner_w - 8, accent)
        elif isinstance(item, list):
            ty, draw = _draw_rich_text(draw, img, inner_x, ty, item,
                                        font_body, font_bold, font_mono_inline, inner_w - 8)

    return y + content_h + 12


# ── Content drawing ──────────────────────────────────────────────────────

def _draw_content(draw, img, card, card_x, card_y, card_width, padding_x, scale):
    """Draw all content. Returns final y."""
    s = scale
    cx = card_x + padding_x
    cy = card_y + int(PADDING_TOP * s)
    content_w = _content_width(card_width, padding_x)
    text_w = content_w

    font_h = get_font("bold", int(HEADER_FONT_SIZE * s))
    font_label = get_font("bold", int(LABEL_FONT_SIZE * s))
    font_body = get_font("regular", int(BODY_FONT_SIZE * s))
    font_bold = get_font("bold", int(BODY_FONT_SIZE * s))
    font_mono_inline = get_font("mono", int(BODY_FONT_SIZE * s))
    font_emoji = get_font("emoji", int(HEADER_FONT_SIZE * s))
    fonts = (font_label, font_body, font_bold, font_mono_inline)

    # ── Header with glow ──
    if card.title:
        lines = word_wrap(card.title, font_h, content_w - 30)
        line_h = measure_text("Ay", font_h)[1]
        hdr_h = len(lines) * (line_h + 4) + int(HEADER_PADDING_Y * s) * 2

        # Header background block (alpha composited)
        hdr_rect = (card_x + int(10 * s), cy - int(8 * s),
                    card_x + card_width - int(10 * s), cy + hdr_h - int(8 * s))
        hdr_overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
        hdr_od = ImageDraw.Draw(hdr_overlay)
        draw_rounded_rect(hdr_od, hdr_rect, CORNER_RADIUS,
                          fill=COLORS['header_bg_start'])
        img.alpha_composite(hdr_overlay)
        draw = ImageDraw.Draw(img)

        ty = cy + int(HEADER_PADDING_Y * s * 0.4)
        for ln in lines:
            # Glow pass (with emoji support)
            draw_glow_text(draw, img, (cx + 14, ty), ln, font_h,
                          COLORS['header_text'], COLORS['header_glow'],
                          glow_radius=8, glow_alpha=70, emoji_font=font_emoji)
            draw = ImageDraw.Draw(img)  # refresh after paste
            ty += line_h + 4
        cy = ty + int(HEADER_PADDING_Y * s) + 24

    # ── Sections ──
    for si, section in enumerate(card.sections):
        if si > 0:
            draw_divider(draw, img, cy, cx, cx + text_w)
            draw = ImageDraw.Draw(img)
            cy += int(SECTION_MARGIN * s * 0.4)

        cy = _draw_section_block(draw, img, cx, cy, section, text_w, fonts)

    return cy


# ── Main render ──────────────────────────────────────────────────────────

def render(card: Card, width=CARD_WIDTH, scale=1, bg_color=None) -> Image.Image:
    s = scale
    card_width = int(width * s)
    padding_x = int(PADDING_X * s)
    margin = 0  # no frame
    radius = int(CORNER_RADIUS * s)

    # Pass 1: measure on oversized canvas
    tmp_h = int(8000 * s)
    tmp = Image.new("RGBA", (card_width + margin * 2, tmp_h), (0, 0, 0, 0))
    tmp_draw = ImageDraw.Draw(tmp)
    card_x, card_y = margin, margin
    final_y = _draw_content(tmp_draw, tmp, card, card_x, card_y, card_width, padding_x, s)
    actual_card_h = int(final_y - card_y + PADDING_BOTTOM * s + NEON_STRIP_HEIGHT)

    # ── Build card on its own image (clips glow automatically) ──
    card_img = Image.new("RGBA", (card_width, actual_card_h), (0, 0, 0, 0))

    # Gradient background
    card_bg = Image.new("RGBA", (card_width, actual_card_h), (15, 14, 23, 255))
    draw_gradient_bg(card_bg, COLORS['bg_gradient_top'],
                     COLORS['bg_gradient_mid'], COLORS['bg_gradient_bottom'])

    # Paste gradient with rounded mask
    card_mask = Image.new("L", (card_width, actual_card_h), 0)
    ImageDraw.Draw(card_mask).rounded_rectangle(
        (0, 0, card_width - 1, actual_card_h - 1), radius=radius, fill=255)
    card_img.paste(card_bg, (0, 0), card_mask)

    # Draw all content onto card_img (coords start at 0,0)
    card_draw = ImageDraw.Draw(card_img)
    _draw_content(card_draw, card_img, card, 0, 0, card_width, padding_x, s)

    # Logo
    _draw_logo(card_img, 0, 0, card_width, actual_card_h, s)

    # Neon strip
    neon_y = actual_card_h - NEON_STRIP_HEIGHT
    neon_draw = ImageDraw.Draw(card_img)
    draw_neon_strip(neon_draw, card_img, neon_y, 2, card_width - 2, NEON_STRIP_HEIGHT)

    # Watermarks (clipped to card shape)
    _draw_watermarks(card_img, 0, 0, card_width, actual_card_h, s)

    # Clip entire card to rounded shape (catches any glow bleed)
    from PIL import ImageChops
    card_img.putalpha(ImageChops.darker(card_img.getchannel('A'), card_mask))

    # ── Compose final canvas ──
    canvas_w = card_width + margin * 2
    canvas_h = actual_card_h + margin * 2

    default_bg = bg_color or "#0a0a12"
    canvas = Image.new("RGBA", (canvas_w, canvas_h), hex_to_rgba(default_bg))

    # Multi-layer shadow for depth
    _draw_card_shadow_layered(canvas, card_x, card_y, card_width, actual_card_h, radius, s)

    # Paste card
    canvas.alpha_composite(card_img, (card_x, card_y))

    # Flatten alpha — Telegram replaces transparent pixels with white
    flat = Image.new("RGBA", canvas.size, hex_to_rgba(default_bg))
    flat.alpha_composite(canvas)
    return flat


def _draw_card_shadow_layered(canvas, cx, cy, cw, ch, radius, scale):
    """Multi-layer shadow: ambient glow + directional drop shadow."""
    s = scale

    # Layer 1: wide ambient shadow (surrounds card evenly)
    pad1 = int(50 * s)
    s1 = Image.new("RGBA", (cw + pad1 * 2, ch + pad1 * 2), (0, 0, 0, 0))
    ImageDraw.Draw(s1).rounded_rectangle(
        (pad1, pad1, pad1 + cw, pad1 + ch), radius=radius,
        fill=(0, 0, 0, 90))
    s1 = s1.filter(ImageFilter.GaussianBlur(int(30 * s)))
    canvas.alpha_composite(s1, (cx - pad1, cy - pad1))

    # Layer 2: directional drop shadow (offset down-right)
    off_x, off_y = int(6 * s), int(8 * s)
    pad2 = int(40 * s)
    s2 = Image.new("RGBA", (cw + pad2 * 2, ch + pad2 * 2), (0, 0, 0, 0))
    ImageDraw.Draw(s2).rounded_rectangle(
        (pad2, pad2, pad2 + cw, pad2 + ch), radius=radius,
        fill=(0, 0, 0, 120))
    s2 = s2.filter(ImageFilter.GaussianBlur(int(20 * s)))
    canvas.alpha_composite(s2, (cx - pad2 + off_x, cy - pad2 + off_y))

    # Layer 3: tight contact shadow (sharp edge definition)
    pad3 = int(16 * s)
    s3 = Image.new("RGBA", (cw + pad3 * 2, ch + pad3 * 2), (0, 0, 0, 0))
    ImageDraw.Draw(s3).rounded_rectangle(
        (pad3, pad3, pad3 + cw, pad3 + ch), radius=radius,
        fill=(0, 0, 0, 60))
    s3 = s3.filter(ImageFilter.GaussianBlur(int(8 * s)))
    canvas.alpha_composite(s3, (cx - pad3 + int(2 * s), cy - pad3 + int(3 * s)))


def _draw_watermarks(canvas, card_x, card_y, card_w, card_h, scale):
    """Tile semi-transparent 'myAITutor' across the card area only."""
    s = scale
    font = get_font("bold", int(28 * s))
    text = "myAITutor"
    tw, th = measure_text(text, font)

    import random
    random.seed(42)

    stamp_w = tw + int(40 * s)
    stamp_h = th + int(20 * s)

    step_x = int(220 * s)
    step_y = int(160 * s)

    # Draw watermarks onto card-sized layer
    wm = Image.new("RGBA", (card_w, card_h), (0, 0, 0, 0))
    for y in range(0, card_h + stamp_h, step_y):
        for x in range(-stamp_w, card_w + stamp_w, step_x):
            angle = random.uniform(-15, 15)
            st = Image.new("RGBA", (stamp_w, stamp_h), (0, 0, 0, 0))
            ImageDraw.Draw(st).text(
                (int(20 * s), int(10 * s)), text, font=font,
                fill=(255, 255, 255, 18))
            st = st.rotate(angle, expand=True, resample=Image.BICUBIC)
            px, py = x, y
            if px >= card_w or py >= card_h:
                continue
            wm.alpha_composite(st, (px, py))

    # Clip to rounded card shape
    from PIL import ImageChops
    mask = Image.new("L", (card_w, card_h), 0)
    ImageDraw.Draw(mask).rounded_rectangle(
        (0, 0, card_w - 1, card_h - 1),
        radius=int(CORNER_RADIUS * s), fill=255)
    wm.putalpha(ImageChops.darker(wm.getchannel('A'), mask))

    canvas.alpha_composite(wm, (card_x, card_y))


def _draw_logo(canvas, card_x, card_y, card_width, card_h, scale):
    """Draw myAITutor logo + text in bottom-right corner."""
    import os
    logo_path = os.path.join(os.path.dirname(__file__), "logo.png")
    if not os.path.exists(logo_path):
        return

    s = scale
    logo_h = int(28 * s)
    logo_img = Image.open(logo_path).convert("RGBA")
    ratio = logo_h / logo_img.height
    logo_w = int(logo_img.width * ratio)
    logo_img = logo_img.resize((logo_w, logo_h), Image.LANCZOS)

    font = get_font("bold", int(16 * s))
    text = "myAITutor"
    tw, th = measure_text(text, font)

    gap = int(6 * s)
    total_w = logo_w + gap + tw
    margin_r = int(20 * s)
    margin_b = int(14 * s)

    bx = card_x + card_width - margin_r - total_w
    by = card_y + card_h - margin_b - logo_h

    # Paste logo icon
    canvas.alpha_composite(logo_img, (bx, by))

    # Draw text
    text_y = by + (logo_h - th) // 2
    draw = ImageDraw.Draw(canvas)
    draw.text((bx + logo_w + gap, text_y),
              text, font=font, fill=(255, 255, 255, 140))
