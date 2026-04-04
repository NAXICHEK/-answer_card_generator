#!/usr/bin/env python3
"""Card Generator — turn structured text into beautiful infographic cards.

Usage:
    python card_generator.py input.txt -o output.png
    echo "text" | python card_generator.py -o output.png
    python card_generator.py input.txt -o output.png --width 1600 --scale 2
"""

import argparse
import sys
import os

# Allow imports from the same directory
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from parser import parse
from renderer import render


def main():
    ap = argparse.ArgumentParser(
        description="Generate an infographic card image from structured text."
    )
    ap.add_argument("input", nargs="?", default=None,
                    help="Input text file (reads stdin if omitted)")
    ap.add_argument("-o", "--output", default="output.png",
                    help="Output PNG path (default: output.png)")
    ap.add_argument("--width", type=int, default=1200,
                    help="Card width in px (default: 1200)")
    ap.add_argument("--scale", type=int, default=1,
                    help="Scale multiplier for HQ/Retina (default: 1)")
    ap.add_argument("--bg-color", default=None,
                    help="Background color behind card, e.g. '#FFFFFF' (default: transparent)")
    args = ap.parse_args()

    # Read input
    if args.input:
        if not os.path.isfile(args.input):
            print(f"Ошибка: файл '{args.input}' не найден.", file=sys.stderr)
            sys.exit(1)
        with open(args.input, "r", encoding="utf-8") as f:
            text = f.read()
    else:
        if sys.stdin.isatty():
            print("Ошибка: укажите входной файл или передайте текст через stdin.",
                  file=sys.stderr)
            sys.exit(1)
        text = sys.stdin.read()

    if not text.strip():
        print("Ошибка: входные данные пусты.", file=sys.stderr)
        sys.exit(1)

    # Parse
    try:
        card = parse(text)
    except ValueError as e:
        print(f"Ошибка парсинга: {e}", file=sys.stderr)
        sys.exit(1)

    # Render
    img = render(card, width=args.width, scale=args.scale, bg_color=args.bg_color)

    # Save
    img.save(args.output, "PNG")
    print(f"Card saved: {args.output} ({img.size[0]}x{img.size[1]}px)")


if __name__ == "__main__":
    main()
