"""Parse the markdown-like input format into a structured card definition."""

import re
from dataclasses import dataclass, field


@dataclass
class CodeBlock:
    language: str
    lines: list  # list of (text, is_highlighted)


@dataclass
class RichSpan:
    """A piece of inline text with style info."""
    text: str
    bold: bool = False
    code: bool = False
    plain: bool = False


@dataclass
class Section:
    label: str           # e.g. "ОШИБКА В ЛОГИКЕ"
    paragraphs: list     # list of items: either list[RichSpan] (text line) or CodeBlock
    is_result: bool = False


@dataclass
class Card:
    title: str = ""
    sections: list = field(default_factory=list)  # list[Section]


# ── Inline parsing ─────────────────────────────────────────────────────────

_INLINE_RE = re.compile(r'(\*\*.*?\*\*|`[^`]+`)')


def parse_inline(text):
    """Split a text line into RichSpan segments."""
    spans = []
    last = 0
    for m in _INLINE_RE.finditer(text):
        if m.start() > last:
            spans.append(RichSpan(text=text[last:m.start()], plain=True))
        raw = m.group(0)
        if raw.startswith('**'):
            spans.append(RichSpan(text=raw[2:-2], bold=True))
        elif raw.startswith('`'):
            spans.append(RichSpan(text=raw[1:-1], code=True))
        last = m.end()
    if last < len(text):
        spans.append(RichSpan(text=text[last:], plain=True))
    if not spans:
        spans.append(RichSpan(text=text, plain=True))
    return spans


# ── Main parser ────────────────────────────────────────────────────────────

_HIGHLIGHT_MARKER = "<<<HIGHLIGHT>>>"


def parse(text):
    """Parse markdown-like text into a Card structure."""
    card = Card()
    lines = text.split('\n')
    i = 0
    current_section = None

    while i < len(lines):
        line = lines[i]
        stripped = line.strip()

        # ── Title (# ...)
        if stripped.startswith('# ') and not stripped.startswith('## '):
            card.title = stripped[2:].strip()
            i += 1
            continue

        # ── Section header (## LABEL:)
        if stripped.startswith('## '):
            # Save previous section
            if current_section is not None:
                card.sections.append(current_section)
            label = stripped[3:].strip()
            # Remove trailing colon for display
            if label.endswith(':'):
                label = label[:-1]
            is_result = 'РЕЗУЛЬТАТ' in label.upper() or 'RESULT' in label.upper()
            current_section = Section(label=label, paragraphs=[], is_result=is_result)
            i += 1
            continue

        # ── Code block (```)
        if stripped.startswith('```'):
            lang = stripped[3:].strip() or "text"
            code_lines = []
            i += 1
            while i < len(lines):
                cl = lines[i]
                if cl.strip().startswith('```') and cl.strip() == '```':
                    i += 1
                    break
                highlighted = _HIGHLIGHT_MARKER in cl
                clean = cl.replace(_HIGHLIGHT_MARKER, '').rstrip()
                code_lines.append((clean, highlighted))
                i += 1
            block = CodeBlock(language=lang, lines=code_lines)
            if current_section is not None:
                current_section.paragraphs.append(block)
            else:
                # Code outside a section — create an implicit one
                current_section = Section(label="", paragraphs=[block])
            continue

        # ── Regular text line
        if stripped and current_section is not None:
            current_section.paragraphs.append(parse_inline(stripped))
            i += 1
            continue

        # ── Blank line — just skip
        i += 1

    if current_section is not None:
        card.sections.append(current_section)

    if not card.title and not card.sections:
        raise ValueError("Не удалось распознать формат входных данных. "
                         "Ожидается заголовок '# ...' и секции '## ...'.")

    return card
