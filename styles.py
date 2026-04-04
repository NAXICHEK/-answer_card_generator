"""Dark theme: colors, fonts, spacing, section styles."""

import os
from PIL import ImageFont

# ── Color palette (Dark Theme) ─────────────────────────────────────────────

COLORS = {
    # Background
    'bg_gradient_top': '#0f0e17',
    'bg_gradient_mid': '#1a1a2e',
    'bg_gradient_bottom': '#16213e',
    'card_bg': '#0f0e17',
    'block_bg': (255, 255, 255, 10),          # rgba(255,255,255,0.04)
    'block_border': (255, 255, 255, 20),       # rgba(255,255,255,0.08)
    'code_bg': '#0d1117',
    'code_border': (99, 102, 241, 77),         # rgba(99,102,241,0.3)

    # Text
    'text_primary': '#E2E8F0',
    'text_secondary': '#94A3B8',
    'text_highlight': '#FFFFFF',
    'body_text': '#E2E8F0',
    'bold_text': '#FFFFFF',

    # Inline code
    'inline_code_bg': (255, 255, 255, 15),     # subtle
    'inline_code_text': '#C678DD',

    # Header
    'header_bg_start': (99, 102, 241, 38),     # rgba(99,102,241,0.15)
    'header_bg_end': (167, 139, 250, 20),      # rgba(167,139,250,0.08)
    'header_border': '#A78BFA',
    'header_text': '#FFFFFF',
    'header_glow': '#A78BFA',

    # Divider
    'divider': (255, 255, 255, 15),            # rgba(255,255,255,0.06)

    # Neon strip at bottom
    'neon_start': '#6366F1',
    'neon_mid': '#A78BFA',
    'neon_end': '#C084FC',

    # Shadow
    'shadow': (0, 0, 0, 80),

    # Code line numbers
    'line_numbers': '#5C6370',
    'line_num_border': (255, 255, 255, 20),
}

# ── Section accent styles ──────────────────────────────────────────────────

SECTION_STYLES = {
    "error": {
        "accent": "#FF6B9D",
        "bg": (255, 107, 157, 15),
        "border": (255, 107, 157, 64),
        "icon": "\u274C",
    },
    "solution": {
        "accent": "#4ADE80",
        "bg": (74, 222, 128, 15),
        "border": (74, 222, 128, 64),
        "icon": "\U0001F527",
    },
    "code": {
        "accent": "#6366F1",
        "bg": (13, 17, 23, 255),
        "border": (99, 102, 241, 77),
        "icon": "\U0001F4BB",
    },
    "result": {
        "accent": "#FBBF24",
        "bg": (251, 191, 36, 15),
        "border": (251, 191, 36, 64),
        "icon": "\U0001F4CC",
    },
    "info": {
        "accent": "#60A5FA",
        "bg": (96, 165, 250, 15),
        "border": (96, 165, 250, 51),
        "icon": "\U0001F4A1",
    },
    "warning": {
        "accent": "#FB923C",
        "bg": (251, 146, 60, 15),
        "border": (251, 146, 60, 64),
        "icon": "\u26A0\uFE0F",
    },
    "tip": {
        "accent": "#22D3EE",
        "bg": (34, 211, 238, 15),
        "border": (34, 211, 238, 51),
        "icon": "\U0001F4A1",
    },
    "default": {
        "accent": "#60A5FA",
        "bg": (96, 165, 250, 15),
        "border": (96, 165, 250, 51),
        "icon": "",
    },
}

# Mapping: keywords in section label → style key
SECTION_KEYWORDS = {
    "error":    ["ОШИБКА", "ERROR", "БАГ", "BUG"],
    "solution": ["РЕШЕНИЕ", "SOLUTION", "ИСПРАВЛЕНИЕ", "FIX"],
    "code":     ["КОД", "CODE", "РЕАЛИЗАЦИЯ", "IMPLEMENTATION"],
    "result":   ["РЕЗУЛЬТАТ", "RESULT", "ИТОГ", "ВЫВОД", "OUTPUT"],
    "info":     ["ИНФОРМАЦИЯ", "INFO", "ОПИСАНИЕ", "ЗАДАЧА", "ПОСТАНОВКА",
                 "ПРИНЦИП", "СРАВНЕНИЕ", "ТЕСТИРОВАНИЕ", "ОПТИМИЗАЦИЯ"],
    "warning":  ["ВНИМАНИЕ", "WARNING", "ОСТОРОЖНО", "ЧАСТАЯ"],
    "tip":      ["СОВЕТ", "TIP", "ПОДСКАЗКА"],
}

# ── Spacing ────────────────────────────────────────────────────────────────

CARD_WIDTH = 1200
PADDING_X = 40
PADDING_TOP = 30
PADDING_BOTTOM = 40
SECTION_MARGIN = 30
HEADER_PADDING_Y = 24
CODE_PADDING = 16
CODE_LINE_NUM_WIDTH = 40
CORNER_RADIUS = 12
LABEL_PADDING_X = 14
LABEL_PADDING_Y = 6
LABEL_RADIUS = 8
RESULT_BORDER_WIDTH = 3
RESULT_PADDING = 20
SHADOW_OFFSET = 8
SHADOW_BLUR_RADIUS = 16
LINE_SPACING = 6
ACCENT_BORDER_WIDTH = 3
NEON_STRIP_HEIGHT = 4

# ── Font helpers ───────────────────────────────────────────────────────────

_FONT_DIR = "C:/Windows/Fonts"


def _find_font(names):
    for n in names:
        p = os.path.join(_FONT_DIR, n)
        if os.path.exists(p):
            return p
    return None


FONT_REGULAR_PATH = _find_font(["segoeui.ttf", "arial.ttf", "tahoma.ttf"])
FONT_BOLD_PATH = _find_font(["segoeuib.ttf", "arialbd.ttf", "tahomabd.ttf"])
FONT_MONO_PATH = _find_font(["CascadiaMono.ttf", "consola.ttf", "couri.ttf"])
FONT_MONO_BOLD_PATH = _find_font(["CascadiaMono.ttf", "consolab.ttf", "couri.ttf"])
FONT_EMOJI_PATH = _find_font(["seguisym.ttf", "seguiemj.ttf"])


def get_font(kind="regular", size=22):
    paths = {
        "regular": FONT_REGULAR_PATH,
        "bold": FONT_BOLD_PATH,
        "mono": FONT_MONO_PATH,
        "mono_bold": FONT_MONO_BOLD_PATH,
        "emoji": FONT_EMOJI_PATH,
    }
    path = paths.get(kind, FONT_REGULAR_PATH)
    if path:
        return ImageFont.truetype(path, size)
    return ImageFont.load_default(size=size)


HEADER_FONT_SIZE = 32
SECTION_FONT_SIZE = 22
CODE_FONT_SIZE = 18
BODY_FONT_SIZE = 20
LABEL_FONT_SIZE = 18

# ── Syntax highlighting — One Dark ────────────────────────────────────────

SYNTAX_COLORS = {
    'keyword': '#C678DD',
    'name_builtin': '#61AFEF',
    'name_function': '#61AFEF',
    'name_decorator': '#C678DD',
    'string': '#98C379',
    'comment': '#5C6370',
    'number': '#D19A66',
    'operator': '#56B6C2',
    'punctuation': '#ABB2BF',
    'variable': '#E06C75',
    'default': '#ABB2BF',
}


def get_section_style(label):
    """Return the style dict for a section based on its label text."""
    upper = label.upper()
    for key, keywords in SECTION_KEYWORDS.items():
        for kw in keywords:
            if kw in upper:
                return SECTION_STYLES[key]
    return SECTION_STYLES["default"]
