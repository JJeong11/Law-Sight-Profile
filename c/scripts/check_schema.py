import sqlite3

DB_PATH = r"D:\01_전예원\대학교 4학년\졸업 프로젝트\한이음 드림업\변호사 law-sight\jupyter 작업물\5월 1주차\lawsight_mvp.db"
conn = sqlite3.connect(DB_PATH)
cur = conn.cursor()

cur.execute("SELECT name FROM sqlite_master WHERE type='table'")
print('Tables:', cur.fetchall())

for table in ['CASE_', 'JUDGMENT']:
    cur.execute(f"PRAGMA table_info({table})")
    rows = cur.fetchall()
    print(f'\n{table} columns:')
    for r in rows:
        print(' ', r)

cur.execute('SELECT COUNT(*) FROM CASE_')
print('\nCASE_ count:', cur.fetchone()[0])
cur.execute('SELECT COUNT(*) FROM JUDGMENT')
print('JUDGMENT count:', cur.fetchone()[0])

cur.execute('SELECT * FROM CASE_ LIMIT 2')
print('\nCASE_ sample:')
for r in cur.fetchall():
    print(' ', r)

cur.execute('SELECT case_id, judgment_id, order_text, claim_text, reason_text, key_nouns FROM JUDGMENT LIMIT 1')
print('\nJUDGMENT sample (truncated):')
for r in cur.fetchall():
    truncated = tuple(str(v)[:60] if isinstance(v, str) else v for v in r)
    print(' ', truncated)

conn.close()
