"""
미분류 6건 처리 (Pattern 2 기준: 긴 쪽 유지, 짧은 쪽 삭제)
case_id: 1313, 1333, 1517, 1518, 1520, 1713
"""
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

TARGET_CASE_IDS = [1313, 1333, 1517, 1518, 1520, 1713]
DELETED_PATH = "c/backend/deleted_judgments.txt"


def main():
    conn = psycopg2.connect(**PG_CONFIG)
    cur = conn.cursor(cursor_factory=RealDictCursor)

    print("=" * 65)
    print(f"미분류 6건 처리  {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 65)

    # ── 1. 삭제 대상 결정 ────────────────────────────────────────
    print("\n[1] 삭제 대상 결정 (긴 쪽 유지, 짧은 쪽 삭제)")
    print(f"  {'case_id':<10}  {'del_jid':<10}  {'keep_jid':<10}  {'diff':>5}  case_number")
    print(f"  {'-'*10}  {'-'*10}  {'-'*10}  {'-'*5}  {'-'*22}")

    to_delete = []

    for case_id in TARGET_CASE_IDS:
        cur.execute(
            "SELECT judgment_id, full_text FROM judgment"
            " WHERE case_id = %s ORDER BY judgment_id",
            (case_id,)
        )
        recs = cur.fetchall()
        if len(recs) != 2:
            print(f"  case_id={case_id}: 레코드 수={len(recs)} → 건너뜀")
            continue

        a, b = recs[0], recs[1]
        len_a = len(a["full_text"] or "")
        len_b = len(b["full_text"] or "")
        diff = abs(len_a - len_b)

        if len_a >= len_b:
            del_id, keep_id = b["judgment_id"], a["judgment_id"]
        else:
            del_id, keep_id = a["judgment_id"], b["judgment_id"]

        # case_number 조회
        cur.execute("SELECT case_number FROM case_ WHERE case_id = %s", (case_id,))
        row = cur.fetchone()
        case_number = row["case_number"] if row else ""

        to_delete.append((del_id, case_id, case_number))
        print(f"  {str(case_id):<10}  {str(del_id):<10}  {str(keep_id):<10}  {diff:>5}  {case_number}")

    # ── 2. 삭제 실행 ─────────────────────────────────────────────
    print(f"\n[2] 삭제 실행 ({len(to_delete)}건)")
    delete_ids = [d for d, c, n in to_delete]
    cur.execute(
        "DELETE FROM judgment WHERE judgment_id = ANY(%s)",
        (delete_ids,)
    )
    deleted_count = cur.rowcount
    conn.commit()
    print(f"  → 삭제 완료: {deleted_count}건")

    # ── 3. 최종 검증 ─────────────────────────────────────────────
    print("\n[3] 최종 검증")
    cur.execute("SELECT COUNT(*) FROM judgment")
    total = cur.fetchone()["count"]
    print(f"  JUDGMENT 총 건수: {total:,}건")

    cur.execute("""
        SELECT COUNT(*) FROM (
            SELECT case_id FROM judgment
            GROUP BY case_id HAVING COUNT(*) > 1
        ) t
    """)
    dup = cur.fetchone()["count"]
    if dup == 0:
        print(f"  case_id 중복: 0건  → 정합성 확인")
    else:
        print(f"  case_id 중복: {dup}건  → 확인 필요")

    # ── 4. deleted_judgments.txt 추가 기록 ───────────────────────
    print(f"\n[4] {DELETED_PATH} 에 추가 기록")
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with open(DELETED_PATH, "a", encoding="utf-8") as f:
        f.write(f"\n[미분류 처리 (Pattern 2 기준)]  {len(to_delete)}건  —  {now_str}\n")
        f.write(f"{'judgment_id':<14}  {'case_id':<10}  case_number\n")
        f.write(f"{'-'*14}  {'-'*10}  {'-'*22}\n")
        for d, c, n in to_delete:
            f.write(f"{str(d):<14}  {str(c):<10}  {n}\n")
    print(f"  → 추가 완료")

    print("\n" + "=" * 65)
    print(f"완료  |  추가 삭제 {deleted_count}건  |  JUDGMENT 총 {total:,}건  |  중복 {dup}건")
    print("=" * 65)

    cur.close()
    conn.close()


if __name__ == "__main__":
    main()
