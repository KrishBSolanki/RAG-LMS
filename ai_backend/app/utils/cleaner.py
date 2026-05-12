import re
import html


def clean_html(raw: str) -> str:
    """Strip HTML tags and decode entities."""
    if not raw:
        return ""
    raw = html.unescape(raw)
    raw = re.sub(r"<style[^>]*>.*?</style>", " ", raw, flags=re.DOTALL | re.IGNORECASE)
    raw = re.sub(r"<script[^>]*>.*?</script>", " ", raw, flags=re.DOTALL | re.IGNORECASE)
    raw = re.sub(r"<[^>]+>", " ", raw)
    raw = re.sub(r"\s+", " ", raw)
    return raw.strip()


def clean_text(text: str) -> str:
    """Normalize whitespace and remove control characters."""
    if not text:
        return ""
    text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def is_meaningful(text: str, min_chars: int = 40) -> bool:
    """Reject empty, very short, or purely numeric/code strings."""
    if not text or len(text) < min_chars:
        return False
    alpha = sum(c.isalpha() for c in text)
    return alpha / len(text) > 0.25
