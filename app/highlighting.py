from markupsafe import Markup
from pygments import highlight
from pygments.formatters import HtmlFormatter
from pygments.lexers import TextLexer, get_lexer_by_name
from pygments.util import ClassNotFound

_FORMATTER = HtmlFormatter(nowrap=False, cssclass="highlight", linenos=False)


def highlight_code(code, language="text"):
    """Return safe highlighted HTML; unknown languages fall back to plain text."""
    try:
        lexer = get_lexer_by_name((language or "text").lower(), stripall=False)
    except (ClassNotFound, ValueError):
        lexer = TextLexer()
    return Markup(highlight(code or "", lexer, _FORMATTER))


def pygments_css():
    return _FORMATTER.get_style_defs(".highlight")
