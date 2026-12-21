"""
JUDGMENT 중복 케이스 상세 분석 (조회 전용)
- case_id가 중복된 66건에 대해 full_text 포함 전 컬럼 비교
"""
import psycopg2
from psycopg2.extras import RealDictCursor

PG_CONFIG = {
    "host": "localhost",
    "port": 5432,
    "user": "postgres",
    "password": "1234",
    "database": "lawsight",
}

COMPARE_COLS = ["full_text", "order_text", "claim_text", "reason_text", "key_nouns"]


def main():
    conn = psycopg2.connect(**PG_CONFIG)
    cur = conn.cursor(cursor_factory=RealDictCursor)

    # 중복 case_id 목록 조회
    cur.execute("""
        SELECT j.case_id, c.case_number, COUNT(*) AS cnt
        FROM   judgment j
        LEFT JOIN case_ c ON c.case_id = j.case_id
        GROUP  BY j.case_id, c.case_number
        HAVING COUNT(*) > 1
        ORDER  BY j.case_id
    """)
    dup_cases = cur.fetchall()

    identical = []
    different = []

    for row in dup_cases:
        case_id = row["case_id"]
        case_number = row["case_number"]

        cur.execute(
            "SELECT * FROM judgment WHERE case_id = %s ORDER BY judgment_id",
            (case_id,)
        )
        records = cur.fetchall()

        # 두 레코드 비교 (cnt=2 가정)
        a, b = records[0], records[1]
        diff_cols = [col for col in COMPARE_COLS if a[col] != b[col]]

        if diff_cols:
            different.append({
                "case_id": case_id,
                "case_number": case_number,
                "judgment_ids": (a["judgment_id"], b["judgment_id"]),
                "diff_cols": diff_cols,
                "records": (a, b),
            })
        else:
            identical.append({
                "case_id": case_id,
                "case_number": case_number,
                "judgment_ids": (a["judgment_id"], b["judgment_id"]),
            })

    total = len(dup_cases)
    print("=" * 70)
    print(f"JUDGMENT 중복 상세 분석  (중복 case_id: {total}건)")
    print("=" * 70)

    # ── 1. 요약 ─────────────────────────────────────────────────────────
    print(f"\n[요약]")
    print(f"  완전 동일 (full_text 포함 모든 컬럼 일치) : {len(identical):>3}건")
    print(f"  내용 다름 (1개 이상 컬럼 불일치)         : {len(different):>3}건")

    # ── 2. 완전 동일 목록 ────────────────────────────────────────────────
    print(f"\n[완전 동일 {len(identical)}건]")
    if identical:
        print(f"  {'case_id':<10}  {'case_number':<22}  judgment_ids")
        print(f"  {'-'*10}  {'-'*22}  {'-'*20}")
        for r in identical:
            jids = f"{r['judgment_ids'][0]}, {r['judgment_ids'][1]}"
            print(f"  {str(r['case_id']):<10}  {str(r['case_number']):<22}  {jids}")
    else:
        print("  없음")

    # ── 3. 내용 다른 목록 ────────────────────────────────────────────────
    print(f"\n[내용 다른 {len(different)}건]")
    if different:
        for i, r in enumerate(different, 1):
            jid_a, jid_b = r["judgment_ids"]
            print(f"\n  [{i}] case_id={r['case_id']}  case_number={r['case_number']}")
            print(f"      judgment_id: {jid_a}  vs  {jid_b}")
            print(f"      불일치 컬럼: {', '.join(r['diff_cols'])}")
            for col in r["diff_cols"]:
                val_a = str(r["records"][0][col] or "")
                val_b = str(r["records"][1][col] or "")
                preview_a = val_a[:80].replace("\n", " ")
                preview_b = val_b[:80].replace("\n", " ")
                len_a = len(val_a)
                len_b = len(val_b)
                print(f"      [{col}]")
                print(f"        A (id={jid_a}, {len_a}자): {preview_a}")
                print(f"        B (id={jid_b}, {len_b}자): {preview_b}")
    else:
        print("  없음")

    print("\n" + "=" * 70)
    print(f"결론: 중복 {total}건 중 완전동일 {len(identical)}건 / 내용다름 {len(different)}건")
    print("=" * 70)

    cur.close()
    conn.close()


if __name__ == "__main__":
    main()
