# 검색 결과 점수 결합 유틸리티
# BM25 점수와 Chroma 점수를 하나의 하이브리드 점수로 통합한다.

from typing import Dict, List, Optional


def merge_and_rerank_results(
    bm25_results: List[Dict],
    vector_results: List[Dict],
    bm25_weight: float = 0.5,
    vector_weight: float = 0.5,
) -> List[Dict]:
    """BM25 + Chroma 결과 병합 — RRF(Reciprocal Rank Fusion) 방식.

    case_id(int)를 병합 키로 사용.
    같은 case_id가 양쪽에 있을 때 벡터 결과의 similarity_percent를 우선 보존.
    """
    k = 60  # RRF 상수 — 낮을수록 상위 랭크에 가중
    scores: Dict[int, Dict] = {}

    # BM25 결과 먼저 등록
    for rank, item in enumerate(bm25_results):
        cid = item["case_id"]
        scores.setdefault(cid, {"item": item, "score": 0.0, "chroma_score": None})
        scores[cid]["score"] += 1 / (k + rank + 1)

    # 벡터 결과 — 이미 있으면 item은 유지하되 chroma_score 저장
    for rank, item in enumerate(vector_results):
        cid = item["case_id"]
        chroma_score = item.get("score")  # Chroma 코사인 유사도 (0~1)

        if cid in scores:
            # 이미 등록됨 — RRF 점수 추가 + 더 높은 chroma_score 채택
            scores[cid]["score"] += 1 / (k + rank + 1)
            existing = scores[cid]["chroma_score"]
            if existing is None or (chroma_score is not None and chroma_score > existing):
                scores[cid]["chroma_score"] = chroma_score
        else:
            # 신규 등록
            scores[cid] = {
                "item":         item,
                "score":        1 / (k + rank + 1),
                "chroma_score": chroma_score,
            }

    # RRF 점수로 정렬 후 similarity_percent 부착
    merged = []
    for v in scores.values():
        result = {**v["item"], "score": round(v["score"], 6)}
        # chroma_score가 있으면 similarity_percent 계산
        cs = v["chroma_score"]
        if cs is not None and 0.0 <= cs <= 1.0:
            result["similarity_percent"] = round(cs * 100, 1)
        else:
            result["similarity_percent"] = None
        merged.append(result)

    return sorted(merged, key=lambda x: x["score"], reverse=True)


def _attach_similarity_percent(results: List[Dict]) -> List[Dict]:
    """하위 호환용 — merge_and_rerank_results 내부에서 직접 처리하므로 현재 미사용."""
    return results