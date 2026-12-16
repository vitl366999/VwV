import hashlib
import json
import os
import sqlite3
import time
from collections.abc import Generator
from contextlib import contextmanager
from typing import Any

from core.config_loader import get_bounds
from core.models import ObservationSignal, StateProjectionItem


class ChronoEngine:
    def __init__(self, db_path: str | None = None):
        if db_path is None:
            env_db = os.environ.get("FIDUSYS_DB_PATH")
            if env_db:
                db_path = env_db
            else:
                base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
                db_path = os.path.join(base_dir, "chrono_state.db")
        self.db_path = db_path
        os.makedirs(os.path.dirname(os.path.abspath(self.db_path)), exist_ok=True)
        self._init_db()

    @contextmanager
    def connection(self) -> Generator[sqlite3.Connection, None, None]:
        conn = sqlite3.connect(self.db_path, timeout=10.0, isolation_level=None)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA synchronous=NORMAL;")
        try:
            yield conn
        finally:
            conn.close()

    def _init_db(self):
        with self.connection() as conn:
            conn.execute(
                "CREATE TABLE IF NOT EXISTS system_meta (key TEXT PRIMARY KEY, value TEXT);"
            )
            conn.execute("""
            CREATE TABLE IF NOT EXISTS teleological_goals (
                goal_id TEXT PRIMARY KEY,
                domain TEXT NOT NULL,
                title TEXT NOT NULL,
                utility_cause TEXT NOT NULL,
                status TEXT NOT NULL,
                created_at REAL NOT NULL
            );
            """)
            conn.execute("""
            CREATE TABLE IF NOT EXISTS user_policies (
                policy_key TEXT PRIMARY KEY,
                is_enabled INTEGER NOT NULL,
                rationale TEXT NOT NULL
            );
            """)
            conn.execute("""
            CREATE TABLE IF NOT EXISTS event_journal (
                event_id INTEGER PRIMARY KEY AUTOINCREMENT,
                version_id INTEGER NOT NULL,
                entity_id TEXT NOT NULL,
                attribute TEXT NOT NULL,
                value_json TEXT NOT NULL,
                source TEXT NOT NULL,
                confidence REAL NOT NULL,
                trace_id TEXT NOT NULL,
                timestamp REAL NOT NULL
            );
            """)
            conn.execute("""
            CREATE TABLE IF NOT EXISTS state_projection (
                entity_id TEXT NOT NULL,
                attribute TEXT NOT NULL,
                value_json TEXT NOT NULL,
                confidence REAL NOT NULL,
                source TEXT NOT NULL,
                version INTEGER NOT NULL,
                updated_at REAL NOT NULL,
                PRIMARY KEY (entity_id, attribute)
            );
            """)
            conn.execute("""
            CREATE TABLE IF NOT EXISTS state_snapshots (
                snapshot_id INTEGER PRIMARY KEY AUTOINCREMENT,
                base_version INTEGER NOT NULL,
                snapshot_json TEXT NOT NULL,
                sha256_hash TEXT NOT NULL,
                created_at REAL NOT NULL
            );
            """)

    def get_latest_version(self) -> int:
        with self.connection() as conn:
            cur = conn.cursor()
            cur.execute("SELECT MAX(version_id) FROM event_journal")
            row = cur.fetchone()
            return row[0] if (row and row[0] is not None) else 0

    def get_projection(self) -> dict[str, StateProjectionItem]:
        with self.connection() as conn:
            cur = conn.cursor()
            cur.execute(
                "SELECT entity_id, attribute, value_json, confidence, source, version, updated_at FROM state_projection"
            )
            res: dict[str, StateProjectionItem] = {}
            for r in cur.fetchall():
                key = f"{r['entity_id']}.{r['attribute']}"
                res[key] = StateProjectionItem(
                    entity_id=r["entity_id"],
                    attribute=r["attribute"],
                    value=json.loads(r["value_json"]),
                    confidence=r["confidence"],
                    source=r["source"],
                    version=r["version"],
                    updated_at=r["updated_at"],
                )
            return res

    def commit_observation(
        self, obs: ObservationSignal, expected_version: int = -1
    ) -> tuple[bool, int, str]:
        with self.connection() as conn:
            try:
                conn.execute("BEGIN IMMEDIATE;")
                cur = conn.cursor()

                cur.execute(
                    "SELECT version, confidence, source FROM state_projection WHERE entity_id = ? AND attribute = ?",
                    (obs.entity_id, obs.attribute),
                )
                row = cur.fetchone()
                current_row_version = row["version"] if row else 0

                if expected_version >= 0 and current_row_version != expected_version:
                    conn.execute("ROLLBACK;")
                    return (
                        False,
                        current_row_version,
                        f"OptimisticLockConflict: expected {expected_version}, current {current_row_version}",
                    )

                source_priority = {
                    "measured": 4,
                    "user_declared": 3,
                    "inferred": 2,
                    "external": 1,
                }
                if row:
                    existing_prio = source_priority.get(row["source"], 1)
                    incoming_prio = source_priority.get(obs.source, 1)
                    if incoming_prio < existing_prio:
                        conn.execute("ROLLBACK;")
                        return (
                            True,
                            current_row_version,
                            "Ignored: existing source has higher priority",
                        )

                cur.execute("SELECT MAX(version_id) FROM event_journal")
                max_v = cur.fetchone()[0] or 0
                next_v = max_v + 1

                now = time.time()
                val_json = json.dumps(obs.value, ensure_ascii=False)

                cur.execute(
                    """
                    INSERT INTO event_journal (version_id, entity_id, attribute, value_json, source, confidence, trace_id, timestamp)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        next_v,
                        obs.entity_id,
                        obs.attribute,
                        val_json,
                        obs.source,
                        obs.confidence,
                        obs.trace_id,
                        now,
                    ),
                )
                event_id = cur.lastrowid

                cur.execute(
                    """
                    INSERT INTO state_projection (entity_id, attribute, value_json, confidence, source, version, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(entity_id, attribute) DO UPDATE SET
                        value_json = excluded.value_json,
                        confidence = excluded.confidence,
                        source = excluded.source,
                        version = excluded.version,
                        updated_at = excluded.updated_at
                    """,
                    (
                        obs.entity_id,
                        obs.attribute,
                        val_json,
                        obs.confidence,
                        obs.source,
                        next_v,
                        now,
                    ),
                )

                conn.execute("COMMIT;")
                return True, next_v, f"Committed event_id={event_id} version={next_v}"
            except Exception as e:
                try:
                    conn.execute("ROLLBACK;")
                except Exception:
                    pass
                return False, 0, f"TransactionRollback: {e!s}"

    def compact_journal_if_needed(
        self, threshold: int | None = None, keep: int | None = None
    ) -> bool:
        bounds = get_bounds()
        if threshold is None:
            threshold = int(bounds.get("journal_compaction_threshold", 500))
        if keep is None:
            keep = int(bounds.get("journal_history_keep", 100))

        with self.connection() as conn:
            conn.execute("BEGIN IMMEDIATE;")
            try:
                cur = conn.cursor()
                cur.execute("SELECT COUNT(*) FROM event_journal")
                count = cur.fetchone()[0]
                if count < threshold:
                    conn.execute("ROLLBACK;")
                    return False

                cur.execute(
                    "SELECT entity_id, attribute, value_json, confidence, source, version FROM state_projection"
                )
                proj_serializable: dict[str, Any] = {}
                for r in cur.fetchall():
                    k = f"{r['entity_id']}.{r['attribute']}"
                    proj_serializable[k] = {
                        "entity_id": r["entity_id"],
                        "attribute": r["attribute"],
                        "value": json.loads(r["value_json"]),
                        "confidence": r["confidence"],
                        "source": r["source"],
                        "version": r["version"],
                    }

                snap_json = json.dumps(
                    proj_serializable, sort_keys=True, ensure_ascii=False
                )
                snap_hash = hashlib.sha256(snap_json.encode("utf-8")).hexdigest()

                cur.execute("SELECT MAX(version_id) FROM event_journal")
                max_v = cur.fetchone()[0] or 0

                conn.execute(
                    "INSERT INTO state_snapshots (base_version, snapshot_json, sha256_hash, created_at) VALUES (?, ?, ?, ?)",
                    (max_v, snap_json, snap_hash, time.time()),
                )

                to_delete = max(0, count - keep)
                if to_delete > 0:
                    conn.execute(
                        "DELETE FROM event_journal WHERE event_id IN (SELECT event_id FROM event_journal ORDER BY event_id ASC LIMIT ?)",
                        (to_delete,),
                    )

                conn.execute("COMMIT;")
            except Exception:
                try:
                    conn.execute("ROLLBACK;")
                except Exception:
                    pass
                raise

            conn.execute("PRAGMA wal_checkpoint(TRUNCATE);")
            return True
