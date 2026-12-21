"""
JUDGMENT 정합성 체크 스크립트 (PostgreSQL, 조회 전용)
"""
import sys
import psycopg2
from psycopg2.extras import RealDictCursor
from datetime import datetime

PG_CONFIG = {
    "host": "localhost",
    "port": 5432,
    "user": "postgres",
    "password": "1234",
    "database": "lawsight",
}

REPORT_PATH = "c/backend/db_integrity_report.txt"


def run_query(cur, sql, params=None):
    cur.execute(sql, params or ())
    return cur.fetchall()


def main():
    lines = []

    def log(msg=""):
        print(msg)
        lines.append(msg)

    try:
        conn = psycopg2.connect(**PG_CONFIG)
        cur = conn.cursor(cursor_factory=RealDictCursor)
    except Exception as e:
        print(f"[ERROR] DB 연결 실패: {e}")
        sys.exit(1)

    log("=" * 60)
    log(f"JUDGMENT 정합성 체크  {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    log("=" * 60)

    # ── 1. 총 건수 ──────────────────────────────────────────────
    log("\n[1] 총 건수")
    (case_count,) = run_query(cur, 'SELECT COUNT(*) FROM case_')[0].values()
    (judgment_count,) = run_query(cur, 'SELECT COUNT(*) FROM judgment')[0].values()
    log(f"  CASE_    : {case_count:,} 건")
    log(f"  JUDGMENT : {judgment_count:,} 건")

    has_issue = False

    # ── 2. JUDGMENT에서 case_id 중복 ────────────────────────────
    log("\n[2] JUDGMENT에서 case_id 중복 건")
    dups = run_query(
        cur,
        """
        SELECT j.case_id, COUNT(*) AS cnt, c.case_number
        FROM   judgment j
        LEFT JOIN case_ c ON c.case_id = j.case_id
        GROUP  BY j.case_id, c.case_number
        HAVING COUNT(*) > 1
        ORDER  BY cnt DESC
        """,
    )
    if dups:
        has_issue = True
        log(f"  → 중복 {len(dups)}건 발견")
        log(f"  {'case_id':<10} {'count':>6}  case_number")
        log(f"  {'-'*10} {'-'*6}  {'-'*20}")
        for r in dups:
            log(f"  {str(r['case_id']):<10} {r['cnt']:>6}  {r['case_number'] or '(NULL)'}")
    else:
        log("  → 중복 없음")

    # ── 3. CASE_에는 있는데 JUDGMENT가 없는 고아 CASE_ ───────────
    log("\n[3] JUDGMENT 없는 고아 CASE_")
    orphan_cases = run_query(
        cur,
        """
        SELECT c.case_id, c.case_number
        FROM   case_ c
        WHERE  NOT EXISTS (
            SELECT 1 FROM judgment j WHERE j.case_id = c.case_id
        )
        ORDER  BY c.case_id
        """,
    )
    if orphan_cases:
        has_issue = True
        log(f"  → {len(orphan_cases)}건 발견")
        log(f"  {'case_id':<10}  case_number")
        log(f"  {'-'*10}  {'-'*20}")
        for r in orphan_cases[:50]:
            log(f"  {str(r['case_id']):<10}  {r['case_number']}")
        if len(orphan_cases) > 50:
            log(f"  ... 이하 {len(orphan_cases) - 50}건 생략 (파일 참고)")
    else:
        log("  → 없음")

    # ── 4. JUDGMENT에는 있는데 CASE_가 없는 고아 JUDGMENT ────────
    log("\n[4] CASE_ 없는 고아 JUDGMENT")
    orphan_judgments = run_query(
        cur,
        """
        SELECT j.judgment_id, j.case_id
        FROM   judgment j
        WHERE  NOT EXISTS (
            SELECT 1 FROM case_ c WHERE c.case_id = j.case_id
        )
        ORDER  BY j.case_id
        """,
    )
    if orphan_judgments:
        has_issue = True
        log(f"  → {len(orphan_judgments)}건 발견")
        log(f"  {'judgment_id':<14}  case_id")
        log(f"  {'-'*14}  {'-'*10}")
        for r in orphan_judgments[:50]:
            log(f"  {str(r['judgment_id']):<14}  {r['case_id']}")
        if len(orphan_judgments) > 50:
            log(f"  ... 이하 {len(orphan_judgments) - 50}건 생략 (파일 참고)")
    else:
        log("  → 없음")

    # ── 결론 ────────────────────────────────────────────────────
    log("\n" + "=" * 60)
    if has_issue:
        log("결과: 이상 건수 있음 → 파일 저장: " + REPORT_PATH)
        log("=" * 60)
        import os, pathlib
        pathlib.Path(REPORT_PATH).parent.mkdir(parents=True, exist_ok=True)
        # 고아 목록 전체를 파일에만 기록
        extra = []
        if len(orphan_cases) > 50:
            extra.append("\n[3 전체] JUDGMENT 없는 고아 CASE_")
            for r in orphan_cases:
                extra.append(f"  {str(r['case_id']):<10}  {r['case_number']}")
        if len(orphan_judgments) > 50:
            extra.append("\n[4 전체] CASE_ 없는 고아 JUDGMENT")
            for r in orphan_judgments:
                extra.append(f"  {str(r['judgment_id']):<14}  {r['case_id']}")
        with open(REPORT_PATH, "w", encoding="utf-8") as f:
            f.write("\n".join(lines + extra))
        print(f"\n→ 보고서 저장 완료: {REPORT_PATH}")
    else:
        log("결과: 이상 없음 (파일 저장 생략)")
        log("=" * 60)

    cur.close()
    conn.close()


if __name__ == "__main__":
    main()
