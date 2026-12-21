import psycopg2
conn = psycopg2.connect(host="localhost", port=5432, user="postgres", password="1234", database="lawsight")
cur = conn.cursor()
cur.execute("SELECT tablename FROM pg_tables WHERE schemaname = 'public' ORDER BY tablename")
for r in cur.fetchall():
    print(r[0])
conn.close()
