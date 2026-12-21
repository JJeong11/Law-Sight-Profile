"""PostgreSQL 연결 테스트 및 lawsight DB 생성."""
import sys, os
_BACKEND_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "backend"))
if _BACKEND_DIR not in sys.path:
    sys.path.insert(0, _BACKEND_DIR)

import psycopg2
from psycopg2 import OperationalError
from app.core.config import settings

def test():
    # 1. postgres DB에 연결해서 lawsight DB 생성
    try:
        conn = psycopg2.connect(
            host=settings.PG_HOST, port=settings.PG_PORT,
            user=settings.PG_USER, password=settings.PG_PASSWORD,
            dbname="postgres",
        )
        conn.autocommit = True
        cur = conn.cursor()
        cur.execute("SELECT 1 FROM pg_database WHERE datname=%s", (settings.PG_DATABASE,))
        if cur.fetchone():
            print(f"DB '{settings.PG_DATABASE}' already exists")
        else:
            cur.execute(f"CREATE DATABASE {settings.PG_DATABASE} ENCODING 'UTF8'")
            print(f"DB '{settings.PG_DATABASE}' created")
        conn.close()
    except OperationalError as e:
        print(f"FAIL (postgres DB): {e}")
        return False

    # 2. lawsight DB에 연결 확인
    try:
        conn = psycopg2.connect(
            host=settings.PG_HOST, port=settings.PG_PORT,
            user=settings.PG_USER, password=settings.PG_PASSWORD,
            dbname=settings.PG_DATABASE,
        )
        cur = conn.cursor()
        cur.execute("SELECT version()")
        print("Connected to:", cur.fetchone()[0][:60])
        conn.close()
        print("Connection OK")
        return True
    except OperationalError as e:
        print(f"FAIL (lawsight DB): {e}")
        return False

if __name__ == "__main__":
    ok = test()
    sys.exit(0 if ok else 1)
