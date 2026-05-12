import os
import logging
from typing import List, Dict

logger = logging.getLogger(__name__)

_model = None


def _load_model():
    global _model
    if _model is None:
        try:
            from sentence_transformers import CrossEncoder
            model_name = os.getenv("RERANKER_MODEL", "cross-encoder/ms-marco-MiniLM-L-6-v2")
            _model = CrossEncoder(model_name)
            logger.info(f"Reranker loaded: {model_name}")
        except Exception as e:
            logger.warning(f"Reranker unavailable: {e}. Returning original order.")
    return _model


def rerank(query: str, chunks: List[Dict], top_n: int = 5) -> List[Dict]:
    """
    Rerank retrieved chunks using a cross-encoder.
    Falls back to score-sorted original order if model unavailable.
    """
    if not chunks:
        return []

    model = _load_model()
    if model is None:
        return sorted(chunks, key=lambda x: x.get("score", 0), reverse=True)[:top_n]

    pairs = [(query, c["text"]) for c in chunks]
    try:
        scores = model.predict(pairs)
        for i, chunk in enumerate(chunks):
            chunk["rerank_score"] = float(scores[i])
        ranked = sorted(chunks, key=lambda x: x["rerank_score"], reverse=True)
        return ranked[:top_n]
    except Exception as e:
        logger.error(f"Reranking failed: {e}")
        return chunks[:top_n]
