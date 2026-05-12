import re


def count_words(text: str) -> int:
    return len(text.split())


def count_tokens_approx(text: str) -> int:
    """Rough token estimate: 1 token ≈ 0.75 words."""
    return int(count_words(text) / 0.75)


def truncate_to_tokens(text: str, max_tokens: int = 512) -> str:
    words = text.split()
    limit = int(max_tokens * 0.75)
    if len(words) <= limit:
        return text
    return " ".join(words[:limit]) + "..."


def split_sentences(text: str):
    return re.split(r"(?<=[.!?])\s+", text)
