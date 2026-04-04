"""Syntax highlighting for code blocks — One Dark theme."""

from pygments import lex
from pygments.lexers import get_lexer_by_name, TextLexer
from pygments.token import Token, Keyword, Name, String, Comment, Number, Operator, Punctuation

from styles import SYNTAX_COLORS


def _color_for_token(ttype):
    if ttype in Token.Keyword:
        return SYNTAX_COLORS['keyword']
    if ttype in Token.Name.Builtin:
        return SYNTAX_COLORS['name_builtin']
    if ttype in Token.Name.Function or ttype in Token.Name.Decorator:
        return SYNTAX_COLORS['name_function']
    if ttype in Token.Name.Class:
        return SYNTAX_COLORS['name_builtin']
    if ttype in Token.Literal.String or ttype in Token.String:
        return SYNTAX_COLORS['string']
    if ttype in Token.Comment:
        return SYNTAX_COLORS['comment']
    if ttype in Token.Literal.Number or ttype in Token.Number:
        return SYNTAX_COLORS['number']
    if ttype in Token.Operator:
        return SYNTAX_COLORS['operator']
    if ttype in Token.Punctuation:
        return SYNTAX_COLORS['punctuation']
    if ttype in Token.Name:
        return SYNTAX_COLORS['variable']
    return SYNTAX_COLORS['default']


def highlight_line(code_text, language="python"):
    """Return [(text, hex_color), ...] for one line of code."""
    try:
        lexer = get_lexer_by_name(language, stripall=False)
    except Exception:
        lexer = TextLexer()

    spans = []
    for ttype, value in lex(code_text, lexer):
        value = value.replace('\n', '')
        if value:
            spans.append((value, _color_for_token(ttype)))
    return spans
