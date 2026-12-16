"""Unified FiduSys Service Facade (SSoT for CLI & MCP adapters)."""
import time
from typing import Any

from core.agent_delegation import AgentDelegationLayer, TaskPriority, ZpdColumn
from core.chrono_engine import ChronoEngine
from core.kahn_arbiter import AcyclicInvariantArbiter
from core.models import IngestionContext, ObservationSignal, ProbeDispatchContext
from core.reconciler import MultiAgentReconciler
from core.supervisor import TeleologicalSupervisor
from core.topology import CANONICAL_DOMAINS, register_standard_topology
from middleware.pipelines import (
    EphemeralTelemetryRingBuffer,
    InboundIngestionPipeline,
    OutboundProbeDispatchPipeline,
)
from probes.host_probes import PROBE_CATALOG


class FiduSysService:
    SYSTEM_VERSION = "3.2-FIDUSYS-OMNI-STRATIFIED"

    def __init__(
        self,
        engine: ChronoEngine | None = None,
        arbiter: AcyclicInvariantArbiter | None = None,
        reconciler: MultiAgentReconciler | None = None,
        supervisor: TeleologicalSupervisor | None = None,
    ):
        self.engine = engine or ChronoEngine()
        if arbiter is None:
            arbiter = AcyclicInvariantArbiter()
            register_standard_topology(arbiter)
        self.arbiter = arbiter
        self.reconciler = reconciler or MultiAgentReconciler(self.engine)
        self.supervisor = supervisor or TeleologicalSupervisor(self.engine, self.arbiter)
        self.ring_buffer = EphemeralTelemetryRingBuffer(capacity=256)
        self.ingest_pipeline = InboundIngestionPipeline(self.ring_buffer)
        self.probe_pipeline = OutboundProbeDispatchPipeline()

    def load_active_policies(self) -> dict[str, bool]:
        policies: dict[str, bool] = {"policy.no_admin_elevation": True}
        with self.engine.connection() as conn:
            for row in conn.execute("SELECT policy_key, is_enabled FROM user_policies"):
                policies[row[0]] = bool(row[1])
        return policies

    def get_status(self) -> dict[str, Any]:
        proj = self.engine.get_projection()
        with self.engine.connection() as conn:
            row = conn.execute(
                "SELECT goal_id, domain, title, utility_cause FROM teleological_goals WHERE status='ACTIVE' LIMIT 1"
            ).fetchone()
            active_goal = dict(row) if row else None
        return {
            "system_version": self.SYSTEM_VERSION,
            "global_version": self.engine.get_latest_version(),
            "active_goal": active_goal,
            "projection_count": len(proj),
            "projection": {
                k: {
                    "val": v.value,
                    "conf": v.confidence,
                    "source": v.source,
                    "v": v.version,
                }
                for k, v in proj.items()
            },
        }

    def next_step(self) -> dict[str, Any]:
        token = self.supervisor.evaluate_next_step()
        return {
            "directive": token.directive_type.value,
            "payload": token.payload,
            "trace_id": token.trace_id,
        }

    def reconcile(self) -> dict[str, Any]:
        app, conf, notes = self.reconciler.reconcile_incoming_manifest()
        indexed = self.reconciler.index_knowledge_artifacts()
        self.reconciler.export_canonical_manifest()
        return {
            "status": "SUCCESS",
            "applied_deltas": app,
            "indexed_knowledge": indexed,
            "conflicts": conf,
            "notes": notes,
        }

    def set_goal(
        self, goal_id: str, domain: str, title: str, utility_cause: str
    ) -> tuple[bool, str]:
        cause = str(utility_cause or "").strip()
        if not goal_id or not title:
            return False, "goal_id and title are required."
        if domain not in CANONICAL_DOMAINS:
            return (
                False,
                f"Invalid domain '{domain}'. Expected one of: {', '.join(CANONICAL_DOMAINS)}",
            )
        if len(cause) < 10:
            return False, "utility_cause must be at least 10 characters (M01)."
        with self.engine.connection() as conn:
            conn.execute(
                "UPDATE teleological_goals SET status = 'ARCHIVED' WHERE status = 'ACTIVE';"
            )
            conn.execute(
                "INSERT OR REPLACE INTO teleological_goals (goal_id, domain, title, utility_cause, status, created_at) VALUES (?, ?, ?, ?, 'ACTIVE', ?);",
                (goal_id, domain, title, cause, time.time()),
            )
        self.reconciler.export_canonical_manifest()
        return True, cause

    def set_policy(
        self, policy_key: str, is_enabled: bool = True, rationale: str = ""
    ) -> dict[str, Any]:
        enabled = 1 if is_enabled else 0
        with self.engine.connection() as conn:
            conn.execute(
                "INSERT OR REPLACE INTO user_policies (policy_key, is_enabled, rationale) VALUES (?, ?, ?);",
                (policy_key, enabled, rationale),
            )
        self.reconciler.export_canonical_manifest()
        return {"policy_key": policy_key, "is_enabled": bool(enabled)}

    def commit_observation(
        self,
        entity_id: str,
        attribute: str,
        value: Any,
        source: str = "user_declared",
        confidence: float = 0.8,
        expected_version: int = -1,
    ) -> dict[str, Any]:
        obs = ObservationSignal(
            entity_id=entity_id,
            attribute=attribute,
            value=value,
            source=source,
            confidence=confidence,
        )
        ok, v, msg = self.engine.commit_observation(obs, expected_version)
        if ok:
            self.reconciler.export_canonical_manifest()
        return {"success": ok, "version": v, "message": msg}

    def run_probe(self, probe_id: str, auto: bool = False) -> dict[str, Any]:
        probe = PROBE_CATALOG.get(probe_id)
        if not probe:
            return {"status": "ERROR", "error": f"Unknown probe_id: {probe_id}"}
        ctx = self.probe_pipeline.execute(
            ProbeDispatchContext(
                probe=probe,
                user_policies=self.load_active_policies(),
                auto_terminal_allowed=auto,
            )
        )
        if ctx.fallback_prompt:
            return {"status": "FALLBACK", "prompt": ctx.fallback_prompt}

        cleaned = self.ingest_pipeline.execute(IngestionContext(raw_payload=ctx.output_payload))
        if not cleaned.errors and not cleaned.is_suppressed:
            obs = ObservationSignal(
                entity_id=cleaned.entity_id,
                attribute=cleaned.attribute,
                value=cleaned.value,
                source=cleaned.source,
                confidence=cleaned.confidence,
                trace_id=cleaned.trace_id,
            )
            ok, v, msg = self.engine.commit_observation(obs, -1)
            if ok and cleaned.metadata:
                meta_obs = ObservationSignal(
                    entity_id=cleaned.entity_id,
                    attribute=f"{cleaned.attribute}_meta",
                    value=cleaned.metadata,
                    source=cleaned.source,
                    confidence=cleaned.confidence,
                    trace_id=cleaned.trace_id,
                )
                self.engine.commit_observation(meta_obs, -1)
            self.reconciler.export_canonical_manifest()
            return {
                "status": "SUCCESS",
                "entity": cleaned.entity_id,
                "attribute": cleaned.attribute,
                "confidence": cleaned.confidence,
                "version": v,
                "message": msg,
                "metadata": cleaned.metadata,
            }
        return {
            "status": "SKIPPED_OR_ERROR",
            "errors": cleaned.errors,
            "suppressed": cleaned.is_suppressed,
        }

    def compact(self, threshold: int | None = None, keep: int | None = None) -> dict[str, bool]:
        compacted = self.engine.compact_journal_if_needed(threshold=threshold, keep=keep)
        return {"compacted": compacted}

    def zpd_list(self, user_id: str = "user_primary") -> dict[str, Any]:
        layer = AgentDelegationLayer(self.engine)
        return {
            "stats": layer.get_delegation_statistics(),
            "mastery": layer.get_user_experience(user_id),
            "tasks": layer.list_tasks(),
        }

    def zpd_add(
        self,
        task_id: str,
        goal_id: str,
        domain: str,
        title: str,
        utility_cause: str,
        zpd_level: int = 1,
        assigned_agent: str = "fidusys-scaffolder",
    ) -> dict[str, Any]:
        layer = AgentDelegationLayer(self.engine)
        tid = layer.create_task_queue_entry(
            task_id,
            goal_id,
            domain,
            title,
            utility_cause,
            zpd_level=zpd_level,
            priority=TaskPriority.MEDIUM,
            assigned_agent=assigned_agent,
        )
        return {"status": "CREATED", "task_id": tid, "column": ZpdColumn.BACKLOG.value}

    def zpd_move(self, task_id: str, column: str) -> dict[str, Any]:
        layer = AgentDelegationLayer(self.engine)
        ok, errs = layer.move_task_column(task_id, ZpdColumn(column))
        return {"success": ok, "errors": errs}

    def zpd_complete(
        self,
        task_id: str,
        skill_name: str,
        reflection: str,
        zpd_level: int = 1,
        mastery_score: float = 0.8,
        artifact_path: str | None = None,
        user_id: str = "user_primary",
    ) -> dict[str, Any]:
        layer = AgentDelegationLayer(self.engine)
        ok = layer.complete_task(task_id, True, reflection, artifact_path)
        if ok:
            layer.update_user_experience(user_id, skill_name, zpd_level, mastery_score, 1)
        return {"success": ok, "skill_name": skill_name, "zpd_level": zpd_level}
