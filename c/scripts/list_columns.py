import psycopg2
conn = psycopg2.connect(host="localhost", port=5432, user="postgres", password="1234", database="lawsight")
cur = conn.cursor()
for tbl in ("case_", "judgment"):
    cur.execute(
        "SELECT column_name, data_type FROM information_schema.columns "
        "WHERE table_schema='public' AND table_name=%s ORDER BY ordinal_position",
        (tbl,)
    )
    print(f"\n[{tbl}]")
    for r in cur.fetchall():
        print(f"  {r[0]} ({r[1]})")
conn.close()
