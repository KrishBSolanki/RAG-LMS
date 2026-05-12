import math
import logging
from typing import List, Dict, Optional
from collections import defaultdict
from .retriever import retrieve
from .reranker import rerank

logger = logging.getLogger(__name__)


def _bm25_score(query_terms: List[str], doc: str, corpus_docs: List[str],
                k1: float = 1.5, b: float = 0.75) -> float:
    """Lightweight in-memory BM25 for post-retrieval keyword boosting."""
    doc_lower = doc.lower()
    words = doc_lower.split()
    avg_len = sum(len(d.split()) for d in corpus_docs) / max(len(corpus_docs), 1)
    score = 0.0
    for term in query_terms:
        tf = words.count(term)
        # idf approximation
        df = sum(1 for d in corpus_docs if term in d.lower())
        idf = math.log((len(corpus_docs) - df + 0.5) / (df + 0.5) + 1)
        score += idf * (tf * (k1 + 1)) / (tf + k1 * (1 - b + b * len(words) / avg_len))
    return score


def hybrid_search(
    query: str,
    top_k: int = 20,
    final_k: int = 5,
    course_id: Optional[int] = None,
    activity_type: Optional[str] = None,
    vector_weight: float = 0.7,
    bm25_weight: float = 0.3,
) -> List[Dict]:
    """
    1. Vector search via Qdrant (semantic)
    2. BM25 keyword boost on retrieved results
    3. Hybrid score = vector_weight * norm_vector + bm25_weight * norm_bm25
    4. Rerank top results with cross-encoder
    5. Return final_k best chunks
    """
    # Step 1: vector retrieval
    vector_results = retrieve(
        query, top_k=top_k, course_id=course_id, activity_type=activity_type
    )
    if not vector_results:
        return []

    # Step 2: BM25 boost
    query_terms = query.lower().split()
    corpus = [r["text"] for r in vector_results]

    bm25_scores = [_bm25_score(query_terms, doc, corpus) for doc in corpus]
    vector_scores = [r["score"] for r in vector_results]

    # Step 3: normalize and combine
    def normalize(scores):
        mn, mx = min(scores), max(scores)
        if mx == mn:
            return [0.5] * len(scores)
        return [(s - mn) / (mx - mn) for s in scores]

    norm_v = normalize(vector_scores)
    norm_b = normalize(bm25_scores)

    for i, result in enumerate(vector_results):
        result["hybrid_score"] = (
            vector_weight * norm_v[i] + bm25_weight * norm_b[i]
        )

    ranked = sorted(vector_results, key=lambda x: x["hybrid_score"], reverse=True)

    # Step 4: rerank top candidates
    candidates = ranked[:min(top_k, len(ranked))]
    final = rerank(query, candidates, top_n=final_k)

    logger.info(
        f"hybrid_search: query='{query[:50]}' "
        f"vector={len(vector_results)} → hybrid={len(candidates)} → reranked={len(final)}"
    )
    return final
