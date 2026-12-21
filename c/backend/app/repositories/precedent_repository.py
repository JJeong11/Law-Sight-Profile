import psycopg2
from psycopg2.extras import RealDictCursor

from app.core.config import settings


class PrecedentRepository:

    def _get_connection(self):
        return psycopg2.connect(
            host=settings.PG_HOST,
            port=settings.PG_PORT,
            user=settings.PG_USER,
            password=settings.PG_PASSWORD,
            dbname=settings.PG_DATABASE,
        )

    def find_detail_by_case_id(self, case_id: int):
        query = """
            SELECT
                c.case_id,
                c.case_number,
                c.case_name,
                c.court_name,
                c.case_type,
                c.decision_date,

                j.judgment_id,
                j.full_text,
                j.order_text,
                j.claim_text,
                j.reason_text,
                j.key_nouns

            FROM case_ c
            LEFT JOIN judgment j
                ON c.case_id = j.case_id

            WHERE c.case_id = %s
        """

        conn = self._get_connection()

        try:
            with conn.cursor(cursor_factory=RealDictCursor) as cursor:
                cursor.execute(query, (case_id,))
                row = cursor.fetchone()

                return dict(row) if row else None

        finally:
            conn.close()

