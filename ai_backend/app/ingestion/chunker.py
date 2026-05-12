from typing import List
from ..utils.cleaner import is_meaningful


def chunk_text(
    text: str,
    chunk_size: int = 400,
    overlap: int = 60,
    min_chunk: int = 60,
) -> List[str]:
    """
    Split text into overlapping word-level chunks.
    chunk_size: target words per chunk
    overlap: words shared between consecutive chunks
    """
    if not text:
        return []
    words = text.split()
    if len(words) <= chunk_size:
        cleaned = text.strip()
        return [cleaned] if is_meaningful(cleaned, min_chars=min_chunk) else []

    chunks = []
    start = 0
    while start < len(words):
        end = min(start + chunk_size, len(words))
        chunk = " ".join(words[start:end])
        if is_meaningful(chunk, min_chars=min_chunk):
            chunks.append(chunk)
        if end == len(words):
            break
        start += chunk_size - overlap

    return chunks


def chunk_with_metadata(
    text: str,
    base_metadata: dict,
    chunk_size: int = 400,
    overlap: int = 60,
) -> List[dict]:
    """Return list of {text, metadata} dicts with chunk_index injected."""
    chunks = chunk_text(text, chunk_size=chunk_size, overlap=overlap)
    result = []
    for i, chunk in enumerate(chunks):
        meta = dict(base_metadata)
        meta["chunk_index"] = i
        meta["chunk_total"] = len(chunks)
        meta["text"] = chunk
        result.append(meta)
    return result
