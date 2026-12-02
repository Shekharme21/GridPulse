
import json
import sqlite3

from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parents[1]

DEFAULT_DB_PATH = BASE_DIR / "data" / "gridpulse.db"


def utc_now():

    return datetime.now(timezone.utc).isoformat()


class IncidentRepository:

    def __init__(self, db_path=DEFAULT_DB_PATH):

        self.db_path = Path(db_path)

        self.db_path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        self.initialize()


    @contextmanager
    def connection(self):

        conn = sqlite3.connect(
            str(self.db_path),
            timeout=10
        )

        conn.row_factory = sqlite3.Row

        conn.execute("PRAGMA foreign_keys = ON")

        try:

            yield conn

            conn.commit()

        except Exception:

            conn.rollback()

            raise

        finally:

            conn.close()


    def initialize(self):

        with self.connection() as conn:

            conn.execute("PRAGMA journal_mode = WAL")

            conn.executescript("""

                CREATE TABLE IF NOT EXISTS incidents (

                    id TEXT PRIMARY KEY,

                    request_id TEXT NOT NULL UNIQUE,

                    report TEXT NOT NULL,

                    section TEXT NOT NULL,

                    confidence TEXT NOT NULL,

                    source TEXT NOT NULL,

                    status TEXT NOT NULL CHECK (
                        status IN (
                            'UNDER_REVIEW',
                            'REVIEW_ACKNOWLEDGED',
                            'ENGINEER_REVIEW_REQUIRED'
                        )
                    ),

                    steps TEXT NOT NULL,

                    current_step INTEGER NOT NULL
                        DEFAULT 0
                        CHECK (current_step >= 0),

                    created_at TEXT NOT NULL,

                    updated_at TEXT NOT NULL

                );


                CREATE TABLE IF NOT EXISTS incident_events (

                    id INTEGER PRIMARY KEY AUTOINCREMENT,

                    incident_id TEXT NOT NULL,

                    event_type TEXT NOT NULL,

                    actor TEXT NOT NULL,

                    details TEXT NOT NULL,

                    created_at TEXT NOT NULL,

                    FOREIGN KEY (incident_id)
                        REFERENCES incidents(id)

                );


                CREATE INDEX IF NOT EXISTS
                    idx_incident_events_incident_id

                ON incident_events(incident_id);

            """)


    @staticmethod
    def row_to_incident(row):

        if row is None:

            return None

        incident = dict(row)

        incident["steps"] = json.loads(
            incident["steps"]
        )

        return incident


    def get(self, incident_id, conn=None):

        if conn is None:

            with self.connection() as connection:

                return self.get(
                    incident_id,
                    connection
                )

        row = conn.execute(

            """
            SELECT *
            FROM incidents
            WHERE id = ?
            """,

            (incident_id,)

        ).fetchone()

        return self.row_to_incident(row)


    def get_by_request_id(self, request_id, conn):

        row = conn.execute(

            """
            SELECT *
            FROM incidents
            WHERE request_id = ?
            """,

            (request_id,)

        ).fetchone()

        return self.row_to_incident(row)


    def insert(self, incident, conn):

        conn.execute(

            """
            INSERT INTO incidents (

                id,
                request_id,
                report,
                section,
                confidence,
                source,
                status,
                steps,
                current_step,
                created_at,
                updated_at

            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,

            (

                incident["id"],

                incident["request_id"],

                incident["report"],

                incident["section"],

                incident["confidence"],

                incident["source"],

                incident["status"],

                json.dumps(
                    incident["steps"],
                    ensure_ascii=False
                ),

                incident["current_step"],

                incident["created_at"],

                incident["updated_at"]

            )
        )


    def update_state(
        self,
        incident_id,
        status,
        current_step,
        conn
    ):

        conn.execute(

            """
            UPDATE incidents

            SET status = ?,
                current_step = ?,
                updated_at = ?

            WHERE id = ?
            """,

            (

                status,

                current_step,

                utc_now(),

                incident_id

            )
        )


    def add_event(
        self,
        incident_id,
        event_type,
        actor,
        details,
        conn
    ):

        conn.execute(

            """
            INSERT INTO incident_events (

                incident_id,
                event_type,
                actor,
                details,
                created_at

            ) VALUES (?, ?, ?, ?, ?)
            """,

            (

                incident_id,

                event_type,

                actor,

                json.dumps(
                    details,
                    ensure_ascii=False
                ),

                utc_now()

            )
        )


    def list_incidents(self, limit=50):

        limit = max(
            1,
            min(int(limit), 100)
        )

        with self.connection() as conn:

            rows = conn.execute(

                """
                SELECT *
                FROM incidents
                ORDER BY created_at DESC
                LIMIT ?
                """,

                (limit,)

            ).fetchall()

            return [

                self.row_to_incident(row)

                for row in rows
            ]


    def get_events(self, incident_id):

        with self.connection() as conn:

            rows = conn.execute(

                """
                SELECT *
                FROM incident_events
                WHERE incident_id = ?
                ORDER BY id ASC
                """,

                (incident_id,)

            ).fetchall()

            events = []

            for row in rows:

                event = dict(row)

                event["details"] = json.loads(
                    event["details"]
                )

                events.append(event)

            return events
