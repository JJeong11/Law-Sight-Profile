"""
JUDGMENT 중복 정리 스크립트
순서: 백업 생성 → 분류 → 삭제 → 검증 → 파일 저장
"""
import os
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

DELETED_PATH = "c/backend/deleted_judgments.txt"
REINDEX_PATH = "c/backend/reindex_needed.txt"
BACKUP_TABLE = "judgment_backup_20260614"


def main():
    conn = psycopg2.connect(**PG_CONFIG)
    cur = conn.cursor(cursor_factory=RealDictCursor)

    # ── 1. 백업 (autocommit으로 즉시 확정) ──────────────────────
    print("=" * 65)
    print(f"JUDGMENT 중복 정리  {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 65)
    print(f"\n[1] 백업 테이블 생성: {BACKUP_TABLE}")

    conn.autocommit = True
    cur.execute(f"DROP TABLE IF EXISTS {BACKUP_TABLE}")
    cur.execute(f"CREATE TABLE {BACKUP_TABLE} AS SELECT * FROM judgment")
    cur.execute(f"SELECT COUNT(*) FROM {BACKUP_TABLE}")
    backup_count = cur.fetchone()["count"]
    print(f"  → 완료 ({backup_count:,}건 복사됨)")
    conn.autocommit = False  # 이후는 트랜잭션 사용

    # ── 2. 중복 쌍 수집 ─────────────────────────────────────────
    print("\n[2] 중복 쌍 분류")
    cur.execute("""
        SELECT j.case_id, c.case_number
        FROM   judgment j
        LEFT JOIN case_ c ON c.case_id = j.case_id
        GROUP  BY j.case_id, c.case_number
        HAVING COUNT(*) > 1
        ORDER  BY j.case_id
    """)
    dup_cases = cur.fetchall()

    pattern1, pattern2, patternB, unclassified = [], [], [], []

    for row in dup_cases:
        case_id = row["case_id"]
        case_number = row["case_number"] or ""

        cur.execute(
            "SELECT judgment_id, full_text FROM judgment"
            " WHERE case_id = %s ORDER BY judgment_id",
            (case_id,)
        )
        recs = cur.fetchall()
        a, b = recs[0], recs[1]
        jid_a, jid_b = a["judgment_id"], b["judgment_id"]
        text_a = a["full_text"] or ""
        text_b = b["full_text"] or ""
        len_a, len_b = len(text_a), len(text_b)
        diff = abs(len_a - len_b)

        if text_a == text_b:
            # Pattern 1: 완전 동일 → 큰 judgment_id 삭제
            del_id = max(jid_a, jid_b)
            pattern1.append((del_id, case_id, case_number))

        elif diff <= 30:
            # Pattern 2: 미세 차이 → 짧은 쪽 삭제
            del_id = jid_b if len_a >= len_b else jid_a
            pattern2.append((del_id, case_id, case_number))

        elif diff > 100:
            # Pattern B: 전혀 다른 사건 → 짧은 쪽 삭제
            del_id = jid_b if len_a >= len_b else jid_a
            patternB.append((del_id, case_id, case_number))

        else:
            # 31~100자 차이: 미분류, 삭제하지 않음
            unclassified.append({
                "case_id": case_id,
                "case_number": case_number,
                "jid_a": jid_a, "jid_b": jid_b,
                "len_a": len_a, "len_b": len_b, "diff": diff,
            })

    total_delete = len(pattern1) + len(pattern2) + len(patternB)
    print(f"  Pattern 1 (완전 동일, 삭제 예정)  : {len(pattern1):>3}건")
    print(f"  Pattern 2 (미세 차이, 삭제 예정)  : {len(pattern2):>3}건")
    print(f"  Pattern B (다른 사건, 삭제 예정)  : {len(patternB):>3}건")
    print(f"  미분류 (31~100자 차이, 보류)       : {len(unclassified):>3}건")
    print(f"  ─────────────────────────────────────")
    print(f"  삭제 예정 합계                     : {total_delete:>3}건")

    if unclassified:
        print("\n  [미분류 — 삭제 안 함, 수동 확인 필요]")
        print(f"  {'case_id':<10}  {'diff':>5}  {'len_a':>6}  {'len_b':>6}  case_number")
        print(f"  {'-'*10}  {'-'*5}  {'-'*6}  {'-'*6}  {'-'*22}")
        for u in unclassified:
            print(f"  {str(u['case_id']):<10}  {u['diff']:>5}  "
                  f"{u['len_a']:>6}  {u['len_b']:>6}  {u['case_number']}")

    # ── 3. 삭제 실행 ─────────────────────────────────────────────
    print(f"\n[3] 삭제 실행 ({total_delete}건)")
    all_delete_ids = (
        [d for d, c, n in pattern1] +
        [d for d, c, n in pattern2] +
        [d for d, c, n in patternB]
    )

    cur.execute(
        "DELETE FROM judgment WHERE judgment_id = ANY(%s)",
        (all_delete_ids,)
    )
    deleted_count = cur.rowcount
    conn.commit()
    print(f"  → 삭제 완료: {deleted_count}건")

    # ── 4. 검증 ─────────────────────────────────────────────────
    print("\n[4] 삭제 후 검증")
    cur.execute("SELECT COUNT(*) FROM judgment")
    remaining = cur.fetchone()["count"]
    print(f"  JUDGMENT 잔여 건수: {remaining:,}건")

    cur.execute("""
        SELECT COUNT(*) FROM (
            SELECT case_id FROM judgment
            GROUP BY case_id HAVING COUNT(*) > 1
        ) t
    """)
    dup_remaining = cur.fetchone()["count"]
    if dup_remaining == 0:
        print(f"  case_id 중복: 0건  → 정합성 확인")
    else:
        print(f"  case_id 중복: {dup_remaining}건  → 미분류 건 포함 (수동 처리 필요)")

    # ── 5. 파일 저장 ─────────────────────────────────────────────
    print("\n[5] 결과 파일 저장")
    os.makedirs("c/backend", exist_ok=True)
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    # deleted_judgments.txt
    with open(DELETED_PATH, "w", encoding="utf-8") as f:
        f.write(f"삭제된 JUDGMENT 목록  {now_str}\n")
        f.write(f"총 {deleted_count}건\n")
        f.write("=" * 65 + "\n\n")
        for label, items in [
            ("Pattern 1 (완전 동일)", pattern1),
            ("Pattern 2 (미세 차이, 공백/익명화)", pattern2),
            ("Pattern B (전혀 다른 사건)", patternB),
        ]:
            f.write(f"[{label}]  {len(items)}건\n")
            f.write(f"{'judgment_id':<14}  {'case_id':<10}  case_number\n")
            f.write(f"{'-'*14}  {'-'*10}  {'-'*22}\n")
            for d, c, n in items:
                f.write(f"{str(d):<14}  {str(c):<10}  {n}\n")
            f.write("\n")

        if unclassified:
            f.write("[미분류 (31~100자 차이, 미삭제)]  " + str(len(unclassified)) + "건\n")
            f.write(f"{'case_id':<10}  {'diff':>5}  {'len_a':>6}  {'len_b':>6}  case_number\n")
            f.write(f"{'-'*10}  {'-'*5}  {'-'*6}  {'-'*6}  {'-'*22}\n")
            for u in unclassified:
                f.write(f"{str(u['case_id']):<10}  {u['diff']:>5}  "
                        f"{u['len_a']:>6}  {u['len_b']:>6}  {u['case_number']}\n")
    print(f"  → {DELETED_PATH}")

    # reindex_needed.txt
    with open(REINDEX_PATH, "w", encoding="utf-8") as f:
        f.write(f"Chroma 재인덱싱 대상 case_id 목록  {now_str}\n")
        f.write(f"Pattern B (전혀 다른 사건 — 짧은 쪽 삭제됨): {len(patternB)}건\n")
        f.write("=" * 65 + "\n\n")
        f.write(f"{'case_id':<10}  case_number\n")
        f.write(f"{'-'*10}  {'-'*22}\n")
        for d, c, n in patternB:
            f.write(f"{str(c):<10}  {n}\n")
    print(f"  → {REINDEX_PATH}")

    print("\n" + "=" * 65)
    print(f"완료  |  삭제 {deleted_count}건  |  잔여 {remaining:,}건  |  중복 {dup_remaining}건")
    if unclassified:
        print(f"주의: 미분류 {len(unclassified)}건은 삭제하지 않았습니다. 수동 확인 필요.")
    print("=" * 65)

    cur.close()
    conn.close()


if __name__ == "__main__":
    main()
