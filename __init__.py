"""Card Generator — turn structured text into infographic card images.

Usage as module:
    from card_generator import generate_card

    # Get PIL Image
    img = generate_card("✅ ОТВЕТ: Заголовок\\n\\n## СЕКЦИЯ\\nТекст...")

    # Get PNG bytes (for Telegram bot.send_photo)
    png_bytes = generate_card_bytes("✅ ОТВЕТ: Заголовок\\n\\n## СЕКЦИЯ\\nТекст...")
"""

import sys
import os

# Allow internal imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from parser import parse
from renderer import render


def generate_card(text: str, width: int = 1200, scale: int = 1, bg_color: str = None):
    """Parse structured text and render to PIL Image.

    Args:
        text: Structured markdown-like text with title and sections.
        width: Card width in pixels (default 1200).
        scale: Scale multiplier for HiDPI (default 1).
        bg_color: Background color hex, e.g. '#0a0a12' (default: dark).

    Returns:
        PIL.Image.Image (RGBA)
    """
    card = parse(text)
    return render(card, width=width, scale=scale, bg_color=bg_color)


def generate_card_bytes(text: str, width: int = 1200, scale: int = 1, bg_color: str = None) -> bytes:
    """Parse structured text and render to PNG bytes.

    Convenient for sending directly via Telegram/HTTP without saving to disk.

    Args:
        text: Structured markdown-like text with title and sections.
        width: Card width in pixels (default 1200).
        scale: Scale multiplier for HiDPI (default 1).
        bg_color: Background color hex (default: dark).

    Returns:
        PNG image as bytes.
    """
    from io import BytesIO
    img = generate_card(text, width=width, scale=scale, bg_color=bg_color)
    buf = BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()
