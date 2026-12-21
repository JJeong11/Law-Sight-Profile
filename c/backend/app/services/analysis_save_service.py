# IRAC 리포트 저장 및 내보내기 서비스
# 새 리포트 방식 (비교 분석) 기준

import json
import logging
from typing import List, Optional

from app.repositories import analysis_repository

logger = logging.getLogger(__name__)


class AnalysisSaveService:

    def __init__(self) -> None:
        analysis_repository.init_table()

    def save_result(self, data: dict) -> int:
        """새 IRAC 리포트를 PostgreSQL에 저장 → result_id 반환.

        win_probability: 프론트에서 0~100으로 전달 → DB 저장 시 0~1로 변환.
        """
        win_prob = data.get("win_probability", 0.0)

        # 프론트가 퍼센트(0~100)로 보내는 경우 → 소수(0~1)로 변환
        if win_prob > 1.0:
            win_prob = round(win_prob / 100, 4)

        data["win_probability"] = win_prob

        return analysis_repository.save(data)

    def get_result(self, result_id: int) -> Optional[dict]:
        """result_id로 단건 조회."""
        result = analysis_repository.get_by_id(result_id)
        if not result:
            logger.warning("리포트 없음 — result_id: %d", result_id)
        return result

    def get_list(self, limit: int = 20, offset: int = 0) -> List[dict]:
        """리포트 목록 조회 — 최신순."""
        return analysis_repository.get_list(limit=limit, offset=offset)

    def delete_result(self, result_id: int) -> None:
        """result_id로 리포트 삭제."""
        analysis_repository.delete(result_id)

    def export_as_json(self, result_id: int) -> Optional[str]:
        """DB에서 조회 후 JSON 문자열로 변환하여 반환."""
        result = self.get_result(result_id)
        if not result:
            return None

        if result.get("created_at"):
            result["created_at"] = result["created_at"].isoformat()

        return json.dumps(result, ensure_ascii=False, indent=2)
