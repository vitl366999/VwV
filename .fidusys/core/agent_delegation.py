import hashlib
import json
import sqlite3
import time
import uuid
from contextlib import contextmanager
from dataclasses import dataclass, field
from enum import Enum

from core.topology import CANONICAL_AGENTS


class DelegationStatus(Enum):
    PENDING = "PENDING"
    ACCEPTED = "ACCEPTED"
    COMPLETED = "COMPLETED"
    REJECTED = "REJECTED"


class TaskPriority(Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"


class ZpdColumn(Enum):
    BACKLOG = "BACKLOG"
    READY = "READY"
    IN_PROGRESS = "IN_PROGRESS"
    REVIEW = "REVIEW"
    DONE = "DONE"

    @classmethod
    def valid_transitions(cls):
        return {
            cls.BACKLOG: [cls.READY],
            cls.READY: [cls.IN_PROGRESS],
            cls.IN_PROGRESS: [cls.REVIEW],
            cls.REVIEW: [cls.DONE, cls.IN_PROGRESS],
            cls.DONE: [],
        }


ZPD_WIP_LIMITS = {
    ZpdColumn.BACKLOG: None,
    ZpdColumn.READY: 3,
    ZpdColumn.IN_PROGRESS: 1,
    ZpdColumn.REVIEW: 2,
    ZpdColumn.DONE: None,
}


@dataclass
class HandoffContract:
    agent_name: str = ""
    input_schema: dict = field(default_factory=dict)
    output_schema: dict = field(default_factory=dict)
    required_fields: list = field(default_factory=list)
    output_required_fields: list = field(
        default_factory=lambda: ["report", "verification"]
    )
    optional_fields: list = field(default_factory=list)
    validation_rules: dict = field(default_factory=dict)

    def validate_input(self, data):
        errors = []
        if not isinstance(data, dict):
            return (False, ["input must be a dict"])
        for field_name in self.required_fields:
            if field_name not in data:
                errors.append("missing required field: " + field_name)
        return (len(errors) == 0, errors)

    def validate_output(self, data):
        errors = []
        if not isinstance(data, dict):
            return (False, ["output must be a dict"])
        fields = (
            self.output_required_fields
            if self.output_required_fields
            else self.required_fields
        )
        for field_name in fields:
            if field_name not in data:
                errors.append("missing required output field: " + field_name)
        return (len(errors) == 0, errors)

    def to_dict(self):
        return {
            "agent_name": self.agent_name,
            "input_schema": self.input_schema,
            "output_schema": self.output_schema,
            "required_fields": self.required_fields,
            "output_required_fields": self.output_required_fields,
            "optional_fields": self.optional_fields,
            "validation_rules": self.validation_rules,
        }

    @classmethod
    def from_dict(cls, d):
        return cls(
            agent_name=d.get("agent_name", ""),
            input_schema=d.get("input_schema", {}),
            output_schema=d.get("output_schema", {}),
            required_fields=d.get("required_fields", []),
            output_required_fields=d.get(
                "output_required_fields", ["report", "verification"]
            ),
            optional_fields=d.get("optional_fields", []),
            validation_rules=d.get("validation_rules", {}),
        )


@dataclass
class DelegationEnvelope:
    envelope_id: str = field(
        default_factory=lambda: f"env_{int(time.time() * 1000)}_{uuid.uuid4().hex[:6]}"
    )
    from_agent: str = ""
    to_agent: str = ""
    goal_id: str = ""
    domain: str = ""
    utility_cause: str = ""
    context: dict = field(default_factory=dict)
    handoff_contract: HandoffContract | None = None
    status: DelegationStatus = DelegationStatus.PENDING
    priority: TaskPriority = TaskPriority.MEDIUM
    created_at: float = field(default_factory=time.time)
    updated_at: float = field(default_factory=time.time)
    completed_at: float | None = None
    trace_id: str = field(default_factory=lambda: f"tr_{int(time.time() * 1000)}_{uuid.uuid4().hex[:6]}")

    def to_dict(self):
        return {
            "envelope_id": self.envelope_id,
            "from_agent": self.from_agent,
            "to_agent": self.to_agent,
            "goal_id": self.goal_id,
            "domain": self.domain,
            "utility_cause": self.utility_cause,
            "context": self.context,
            "handoff_contract": self.handoff_contract.to_dict()
            if self.handoff_contract is not None
            else None,
            "status": self.status.value
            if hasattr(self.status, "value")
            else self.status,
            "priority": self.priority.value
            if hasattr(self.priority, "value")
            else self.priority,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "completed_at": self.completed_at,
            "trace_id": self.trace_id,
        }

    @classmethod
    def from_dict(cls, d):
        status = DelegationStatus(d.get("status", "PENDING"))
        priority = TaskPriority(d.get("priority", "MEDIUM"))
        contract = (
            HandoffContract.from_dict(d["handoff_contract"])
            if d.get("handoff_contract") is not None
            else None
        )
        return cls(
            envelope_id=d.get("envelope_id", ""),
            from_agent=d.get("from_agent", ""),
            to_agent=d.get("to_agent", ""),
            goal_id=d.get("goal_id", ""),
            domain=d.get("domain", ""),
            utility_cause=d.get("utility_cause", ""),
            context=d.get("context", {}),
            handoff_contract=contract,
            status=status,
            priority=priority,
            created_at=d.get("created_at", time.time()),
            updated_at=d.get("updated_at", time.time()),
            completed_at=d.get("completed_at", None),
            trace_id=d.get("trace_id", f"tr_{int(time.time() * 1000)}_{uuid.uuid4().hex[:6]}"),
        )

    def compute_hash(self):
        serialized = json.dumps(self.to_dict(), sort_keys=True, ensure_ascii=False)
        return hashlib.sha256(serialized.encode("utf-8")).hexdigest()


@dataclass
class TaskQueueEntry:
    task_id: str = field(default_factory=lambda: f"task_{int(time.time() * 1000)}_{uuid.uuid4().hex[:6]}")
    goal_id: str = ""
    domain: str = ""
    title: str = ""
    utility_cause: str = ""
    assigned_agent: str | None = None
    column: ZpdColumn = ZpdColumn.BACKLOG
    priority: TaskPriority = TaskPriority.MEDIUM
    zpd_level: int = 1
    created_at: float = field(default_factory=time.time)
    moved_at: float | None = None
    completed_at: float | None = None
    dod_met: bool = False
    reflection: str = ""
    artifact_path: str | None = None
    trace_id: str = field(default_factory=lambda: f"tr_{int(time.time() * 1000)}_{uuid.uuid4().hex[:6]}")

    def to_dict(self):
        return {
            "task_id": self.task_id,
            "goal_id": self.goal_id,
            "domain": self.domain,
            "title": self.title,
            "utility_cause": self.utility_cause,
            "assigned_agent": self.assigned_agent,
            "column": self.column.value
            if hasattr(self.column, "value")
            else self.column,
            "priority": self.priority.value
            if hasattr(self.priority, "value")
            else self.priority,
            "zpd_level": self.zpd_level,
            "created_at": self.created_at,
            "moved_at": self.moved_at,
            "completed_at": self.completed_at,
            "dod_met": self.dod_met,
            "reflection": self.reflection,
            "artifact_path": self.artifact_path,
            "trace_id": self.trace_id,
        }


class AgentDelegationLayer:
    def __init__(self, engine, db_path: str | None = None):
        self.engine = engine
        # Unified M03 SSoT: store delegation tables in engine.db_path by default
        self.db_path = db_path if db_path is not None else engine.db_path
        self.contracts: dict[str, HandoffContract] = {}
        self._init_delegation_tables()
        self._register_default_contracts()

    def _get_connection(self):
        conn = sqlite3.connect(self.db_path, timeout=10.0, isolation_level=None)
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA synchronous=NORMAL;")
        return conn

    @contextmanager
    def _connection(self):
        if self.db_path == self.engine.db_path:
            with self.engine.connection() as conn:
                yield conn
        else:
            conn = self._get_connection()
            try:
                yield conn
            finally:
                conn.close()

    def _init_delegation_tables(self):
        conn = self._get_connection()
        try:
            conn.execute("""CREATE TABLE IF NOT EXISTS delegation_envelopes (
                envelope_id TEXT PRIMARY KEY,
                from_agent TEXT,
                to_agent TEXT,
                goal_id TEXT,
                domain TEXT,
                utility_cause TEXT,
                context_json TEXT,
                handoff_contract_json TEXT,
                status TEXT,
                priority TEXT,
                created_at REAL,
                updated_at REAL,
                completed_at REAL,
                trace_id TEXT
            )""")
            conn.execute("""CREATE TABLE IF NOT EXISTS task_queue (
                task_id TEXT PRIMARY KEY,
                goal_id TEXT,
                domain TEXT,
                title TEXT,
                utility_cause TEXT,
                assigned_agent TEXT,
                column_name TEXT,
                priority TEXT,
                zpd_level INTEGER,
                created_at REAL,
                moved_at REAL,
                completed_at REAL,
                dod_met INTEGER,
                reflection TEXT,
                artifact_path TEXT,
                trace_id TEXT
            )""")
            conn.execute("""CREATE TABLE IF NOT EXISTS user_experience_space (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT DEFAULT 'user_primary',
                skill_name TEXT,
                zpd_level INTEGER DEFAULT 1,
                mastery_score REAL DEFAULT 0.0,
                tasks_completed INTEGER DEFAULT 0,
                last_updated REAL,
                UNIQUE(user_id, skill_name)
            )""")
            conn.execute("""CREATE TABLE IF NOT EXISTS delegation_events (
                event_id INTEGER PRIMARY KEY AUTOINCREMENT,
                envelope_id TEXT,
                event_type TEXT,
                from_agent TEXT,
                to_agent TEXT,
                timestamp REAL,
                details_json TEXT
            )""")
        finally:
            conn.close()

    def _register_default_contracts(self):
        for agent_name in CANONICAL_AGENTS:
            self.register_contract(
                HandoffContract(
                    agent_name=agent_name,
                    required_fields=["goal_id", "domain", "utility_cause"],
                    output_required_fields=["report", "verification"],
                    optional_fields=["context"],
                )
            )

    def get_contract(self, agent_name):
        return self.contracts.get(agent_name)

    def register_contract(self, contract: HandoffContract):
        self.contracts[contract.agent_name] = contract

    def create_delegation(
        self,
        from_agent,
        to_agent,
        goal_id,
        domain,
        utility_cause,
        context,
        priority=TaskPriority.MEDIUM,
    ):
        envelope = DelegationEnvelope(
            from_agent=from_agent,
            to_agent=to_agent,
            goal_id=goal_id,
            domain=domain,
            utility_cause=utility_cause,
            context=context,
            priority=priority,
        )
        contract = self.get_contract(to_agent)
        if contract is not None:
            envelope.handoff_contract = contract
        conn = self._get_connection()
        try:
            conn.execute("BEGIN IMMEDIATE;")
            conn.execute(
                """INSERT INTO delegation_envelopes
                (envelope_id, from_agent, to_agent, goal_id, domain, utility_cause, context_json, handoff_contract_json, status, priority, created_at, updated_at, completed_at, trace_id)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    envelope.envelope_id,
                    envelope.from_agent,
                    envelope.to_agent,
                    envelope.goal_id,
                    envelope.domain,
                    envelope.utility_cause,
                    json.dumps(envelope.context, ensure_ascii=False),
                    json.dumps(envelope.handoff_contract.to_dict(), ensure_ascii=False)
                    if envelope.handoff_contract
                    else None,
                    envelope.status.value,
                    envelope.priority.value,
                    envelope.created_at,
                    envelope.updated_at,
                    envelope.completed_at,
                    envelope.trace_id,
                ),
            )
            self._record_event(
                conn,
                envelope.envelope_id,
                "created",
                envelope.from_agent,
                envelope.to_agent,
                {"status": envelope.status.value},
            )
            conn.execute("COMMIT;")
        finally:
            conn.close()
        return envelope

    def accept_delegation(self, envelope_id, to_agent):
        envelope = self._load_envelope(envelope_id)
        if (
            envelope is None
            or envelope.status != DelegationStatus.PENDING
            or envelope.to_agent != to_agent
        ):
            return False
        envelope.status = DelegationStatus.ACCEPTED
        envelope.updated_at = time.time()
        conn = self._get_connection()
        try:
            conn.execute("BEGIN IMMEDIATE;")
            conn.execute(
                "UPDATE delegation_envelopes SET status = ?, updated_at = ? WHERE envelope_id = ?",
                (envelope.status.value, envelope.updated_at, envelope_id),
            )
            self._record_event(
                conn,
                envelope_id,
                "accepted",
                envelope.from_agent,
                envelope.to_agent,
                {"by": to_agent},
            )
            conn.execute("COMMIT;")
        finally:
            conn.close()
        return True

    def complete_delegation(self, envelope_id, output_data, to_agent):
        envelope = self._load_envelope(envelope_id)
        if envelope is None:
            return (False, ["envelope not found"])
        if envelope.to_agent != to_agent:
            return (False, ["wrong agent completing delegation"])
        if envelope.status != DelegationStatus.ACCEPTED:
            return (
                False,
                [f"invalid delegation status: {envelope.status.value}, expected ACCEPTED"],
            )
        contract = self.get_contract(to_agent)
        if contract is not None:
            valid, errors = contract.validate_output(output_data)
            if not valid:
                return (False, errors)
        envelope.status = DelegationStatus.COMPLETED
        envelope.completed_at = time.time()
        envelope.updated_at = envelope.completed_at
        conn = self._get_connection()
        try:
            conn.execute("BEGIN IMMEDIATE;")
            conn.execute(
                "UPDATE delegation_envelopes SET status = ?, completed_at = ?, updated_at = ? WHERE envelope_id = ?",
                (
                    envelope.status.value,
                    envelope.completed_at,
                    envelope.updated_at,
                    envelope_id,
                ),
            )
            self._record_event(
                conn,
                envelope_id,
                "completed",
                envelope.from_agent,
                envelope.to_agent,
                {"output": output_data},
            )
            conn.execute("COMMIT;")
        finally:
            conn.close()
        return (True, [])

    def reject_delegation(self, envelope_id, reason, to_agent):
        envelope = self._load_envelope(envelope_id)
        if (
            envelope is None
            or envelope.to_agent != to_agent
            or envelope.status not in (DelegationStatus.PENDING, DelegationStatus.ACCEPTED)
        ):
            return False
        envelope.status = DelegationStatus.REJECTED
        envelope.updated_at = time.time()
        conn = self._get_connection()
        try:
            conn.execute("BEGIN IMMEDIATE;")
            conn.execute(
                "UPDATE delegation_envelopes SET status = ?, updated_at = ? WHERE envelope_id = ?",
                (envelope.status.value, envelope.updated_at, envelope_id),
            )
            self._record_event(
                conn,
                envelope_id,
                "rejected",
                envelope.from_agent,
                envelope.to_agent,
                {"reason": reason},
            )
            conn.execute("COMMIT;")
        finally:
            conn.close()
        return True

    def _load_envelope(self, envelope_id):
        conn = self._get_connection()
        try:
            cursor = conn.execute(
                "SELECT * FROM delegation_envelopes WHERE envelope_id = ?",
                (envelope_id,),
            )
            row = cursor.fetchone()
            columns = [desc[0] for desc in cursor.description]
        finally:
            conn.close()
        if row is None:
            return None
        d = dict(zip(columns, row))
        d["context"] = json.loads(d["context_json"]) if d.get("context_json") else {}
        d["handoff_contract"] = (
            json.loads(d["handoff_contract_json"])
            if d.get("handoff_contract_json")
            else None
        )
        return DelegationEnvelope.from_dict(d)

    def _record_event(
        self, conn, envelope_id, event_type, from_agent, to_agent, details
    ):
        conn.execute(
            "INSERT INTO delegation_events (envelope_id, event_type, from_agent, to_agent, timestamp, details_json) VALUES (?, ?, ?, ?, ?, ?)",
            (
                envelope_id,
                event_type,
                from_agent,
                to_agent,
                time.time(),
                json.dumps(details, ensure_ascii=False),
            ),
        )

    def create_task_queue_entry(
        self,
        task_id,
        goal_id,
        domain,
        title,
        utility_cause,
        zpd_level=1,
        priority=TaskPriority.MEDIUM,
        assigned_agent=None,
    ):
        entry = TaskQueueEntry(
            task_id=task_id,
            goal_id=goal_id,
            domain=domain,
            title=title,
            utility_cause=utility_cause,
            assigned_agent=assigned_agent,
            column=ZpdColumn.BACKLOG,
            priority=priority,
            zpd_level=zpd_level,
        )
        conn = self._get_connection()
        try:
            conn.execute(
                """INSERT INTO task_queue
                (task_id, goal_id, domain, title, utility_cause, assigned_agent, column_name, priority, zpd_level, created_at, moved_at, completed_at, dod_met, reflection, artifact_path, trace_id)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    entry.task_id,
                    entry.goal_id,
                    entry.domain,
                    entry.title,
                    entry.utility_cause,
                    entry.assigned_agent,
                    entry.column.value,
                    entry.priority.value,
                    entry.zpd_level,
                    entry.created_at,
                    entry.moved_at,
                    entry.completed_at,
                    1 if entry.dod_met else 0,
                    entry.reflection,
                    entry.artifact_path,
                    entry.trace_id,
                ),
            )
        finally:
            conn.close()
        return entry.task_id

    def _load_task_entry(self, task_id):
        conn = self._get_connection()
        try:
            cursor = conn.execute(
                "SELECT * FROM task_queue WHERE task_id = ?", (task_id,)
            )
            row = cursor.fetchone()
            columns = [desc[0] for desc in cursor.description]
        finally:
            conn.close()
        if row is None:
            return None
        d = dict(zip(columns, row))
        return TaskQueueEntry(
            task_id=d["task_id"],
            goal_id=d.get("goal_id", ""),
            domain=d.get("domain", ""),
            title=d.get("title", ""),
            utility_cause=d.get("utility_cause", ""),
            assigned_agent=d.get("assigned_agent"),
            column=ZpdColumn(d["column_name"])
            if d.get("column_name")
            else ZpdColumn.BACKLOG,
            priority=TaskPriority(d["priority"])
            if d.get("priority")
            else TaskPriority.MEDIUM,
            zpd_level=d.get("zpd_level", 1),
            created_at=d.get("created_at", time.time()),
            moved_at=d.get("moved_at"),
            completed_at=d.get("completed_at"),
            dod_met=bool(d["dod_met"]),
            reflection=d.get("reflection", ""),
            artifact_path=d.get("artifact_path"),
            trace_id=d.get("trace_id", f"tr_{int(time.time() * 1000)}_{uuid.uuid4().hex[:6]}"),
        )

    def move_task_column(self, task_id, new_column: ZpdColumn):
        conn = self._get_connection()
        try:
            conn.execute("BEGIN IMMEDIATE;")
            cur = conn.execute(
                "SELECT column_name, goal_id FROM task_queue WHERE task_id = ?",
                (task_id,),
            )
            row = cur.fetchone()
            if row is None:
                conn.execute("ROLLBACK;")
                return (False, ["task not found"])
            current = ZpdColumn(row[0])
            goal_id = row[1]
            if new_column not in ZpdColumn.valid_transitions().get(current, []):
                conn.execute("ROLLBACK;")
                return (
                    False,
                    [
                        "invalid transition from "
                        + current.value
                        + " to "
                        + new_column.value
                    ],
                )

            wip_limit = ZPD_WIP_LIMITS.get(new_column)
            if wip_limit is not None:
                cnt_row = conn.execute(
                    "SELECT COUNT(*) FROM task_queue WHERE column_name = ? AND goal_id = ?",
                    (new_column.value, goal_id),
                ).fetchone()
                count = cnt_row[0]
                if count >= wip_limit:
                    conn.execute("ROLLBACK;")
                    return (
                        False,
                        [
                            "WIP limit exceeded for column "
                            + new_column.value
                            + ": "
                            + str(count)
                            + "/"
                            + str(wip_limit)
                        ],
                    )

            moved_at = time.time()
            conn.execute(
                "UPDATE task_queue SET column_name = ?, moved_at = ? WHERE task_id = ?",
                (new_column.value, moved_at, task_id),
            )
            conn.execute("COMMIT;")
            return (True, [])
        except Exception as e:
            try:
                conn.execute("ROLLBACK;")
            except Exception:
                pass
            return (False, [str(e)])
        finally:
            conn.close()

    def complete_task(self, task_id, dod_met, reflection, artifact_path=None):
        entry = self._load_task_entry(task_id)
        if entry is None:
            return False
        completed_at = time.time()
        conn = self._get_connection()
        try:
            conn.execute("BEGIN IMMEDIATE;")
            if dod_met:
                conn.execute(
                    "UPDATE task_queue SET dod_met = ?, reflection = ?, artifact_path = ?, completed_at = ?, column_name = ?, moved_at = ? WHERE task_id = ?",
                    (1, reflection, artifact_path, completed_at, ZpdColumn.DONE.value, completed_at, task_id),
                )
            else:
                conn.execute(
                    "UPDATE task_queue SET dod_met = ?, reflection = ?, artifact_path = ?, completed_at = ? WHERE task_id = ?",
                    (0, reflection, artifact_path, completed_at, task_id),
                )
            conn.execute("COMMIT;")
        except Exception:
            try:
                conn.execute("ROLLBACK;")
            except Exception:
                pass
            raise
        finally:
            conn.close()
        return True

    def update_user_experience(
        self, user_id, skill_name, zpd_level, mastery_score, tasks_completed=1
    ):
        conn = self._get_connection()
        try:
            conn.execute(
                """INSERT INTO user_experience_space (user_id, skill_name, zpd_level, mastery_score, tasks_completed, last_updated)
                VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(user_id, skill_name) DO UPDATE SET
                    zpd_level = excluded.zpd_level,
                    mastery_score = excluded.mastery_score,
                    tasks_completed = user_experience_space.tasks_completed + excluded.tasks_completed,
                    last_updated = excluded.last_updated""",
                (
                    user_id,
                    skill_name,
                    zpd_level,
                    mastery_score,
                    tasks_completed,
                    time.time(),
                ),
            )
        finally:
            conn.close()

    def get_user_experience(self, user_id, skill_name=None):
        conn = self._get_connection()
        try:
            if skill_name is None:
                cursor = conn.execute(
                    "SELECT * FROM user_experience_space WHERE user_id = ?", (user_id,)
                )
            else:
                cursor = conn.execute(
                    "SELECT * FROM user_experience_space WHERE user_id = ? AND skill_name = ?",
                    (user_id, skill_name),
                )
            rows = cursor.fetchall()
            columns = [desc[0] for desc in cursor.description]
        finally:
            conn.close()
        return [dict(zip(columns, row)) for row in rows]


    def list_tasks(self) -> list[dict]:
        with self._connection() as conn:
            rows = conn.execute(
                "SELECT task_id, goal_id, domain, title, column_name, zpd_level, dod_met FROM task_queue ORDER BY created_at DESC"
            ).fetchall()
            return [
                {
                    "task_id": r[0],
                    "goal_id": r[1],
                    "domain": r[2],
                    "title": r[3],
                    "column": r[4],
                    "zpd_level": r[5],
                    "dod_met": bool(r[6]),
                }
                for r in rows
            ]

    def get_delegation_statistics(self):
        conn = self._get_connection()
        try:
            status_counts = {
                r[0]: r[1]
                for r in conn.execute(
                    "SELECT status, COUNT(*) FROM delegation_envelopes GROUP BY status"
                ).fetchall()
            }
            task_count = conn.execute("SELECT COUNT(*) FROM task_queue").fetchone()[0]
            column_counts = {
                r[0]: r[1]
                for r in conn.execute(
                    "SELECT column_name, COUNT(*) FROM task_queue GROUP BY column_name"
                ).fetchall()
            }
        finally:
            conn.close()
        return {
            "envelopes_by_status": status_counts,
            "total_tasks": task_count,
            "tasks_by_column": column_counts,
        }
