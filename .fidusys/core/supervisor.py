from core.chrono_engine import ChronoEngine
from core.config_loader import get_bounds
from core.fsm import ExperientialSpaceFSM
from core.kahn_arbiter import AcyclicInvariantArbiter
from core.models import DirectiveToken, DirectiveType, SystemPhase, TeleologicalGoal
from core.topology import NODE_TO_PROBE_HINT


def _is_fact_satisfied(val: object) -> bool:
    if isinstance(val, bool):
        return val
    if isinstance(val, (int, float)):
        return val > 0
    if isinstance(val, str):
        return val.strip().lower() not in (
            "", "false", "0", "no", "error", "failed", "none", "null"
        )
    if isinstance(val, dict):
        if "ready" in val:
            return _is_fact_satisfied(val["ready"])
        if "value" in val:
            return _is_fact_satisfied(val["value"])
        return len(val) > 0
    if isinstance(val, (list, tuple, set)):
        return len(val) > 0
    return False


class TeleologicalSupervisor:
    def __init__(self, engine: ChronoEngine, arbiter: AcyclicInvariantArbiter):
        self.engine = engine
        self.arbiter = arbiter
        self.fsm = ExperientialSpaceFSM(SystemPhase.S0_UNINITIALIZED)

    def _resolve_leaf_probes(
        self,
        node: str,
        eval_results: dict[str, tuple[bool, float]],
        active_policies: set[str],
        prereq_min: float,
        visited: set[str] | None = None,
    ) -> list[str]:
        if visited is None:
            visited = set()
        if node in visited:
            return []
        visited.add(node)

        direct = NODE_TO_PROBE_HINT.get(node)
        if direct:
            return [direct]

        probes: list[str] = []
        strats = [
            s
            for s in self.arbiter.strategies.values()
            if s.target_capability == node
            and not any(p in active_policies for p in s.disallowed_policies)
        ]
        for strat in strats:
            for req in strat.required_nodes:
                r_stat, r_conf = eval_results.get(req, (False, 0.0))
                if not r_stat or r_conf < prereq_min:
                    for p in self._resolve_leaf_probes(
                        req, eval_results, active_policies, prereq_min, visited
                    ):
                        if p not in probes:
                            probes.append(p)
        return probes

    def evaluate_next_step(self) -> DirectiveToken:
        if not self.fsm.transition(
            SystemPhase.S1_TELEOLOGY_ALIGNMENT, True, "evaluate_next_step"
        ):
            self.fsm = ExperientialSpaceFSM(SystemPhase.S0_UNINITIALIZED)
            self.fsm.transition(
                SystemPhase.S1_TELEOLOGY_ALIGNMENT, True, "reset_to_s1"
            )

        with self.engine.connection() as conn:
            cur = conn.cursor()
            cur.execute(
                "SELECT goal_id, domain, title, utility_cause FROM teleological_goals WHERE status = 'ACTIVE' LIMIT 1"
            )
            goal_row = cur.fetchone()
            cur.execute("SELECT COUNT(*) FROM event_journal")
            journal_count = cur.fetchone()[0]

        if not goal_row:
            return DirectiveToken(
                directive_type=DirectiveType.GOAL_ELICITATION,
                payload={
                    "phase": self.fsm.current_phase.value,
                    "instruction": "Активная цель не выбрана. Согласуйте цель и причину полезности (UtilityCause).",
                    "prompt": "Какую инженерную цель или компетенцию мы настраиваем? Укажите: ради чего (UtilityCause)?",
                },
                trace_id="supervisor_goal_check",
            )

        goal = TeleologicalGoal(
            goal_id=goal_row["goal_id"],
            domain=goal_row["domain"],
            title=goal_row["title"],
            utility_cause=goal_row["utility_cause"],
        )

        bounds = get_bounds()
        prereq_min = float(bounds.get("prereq_confidence_min", 0.7))
        target_min = float(bounds.get("target_confidence_min", 0.75))

        proj = self.engine.get_projection()
        verified_facts = {
            k: (True, v.confidence)
            for k, v in proj.items()
            if _is_fact_satisfied(v.value) and v.confidence >= prereq_min
        }

        with self.engine.connection() as conn:
            cur = conn.cursor()
            cur.execute("SELECT policy_key FROM user_policies WHERE is_enabled = 1")
            active_policies = {r[0] for r in cur.fetchall()}

        self.fsm.transition(SystemPhase.S3_EPISTEMIC_PROBING, True, "active_goal_found")
        eval_results = self.arbiter.cascade_evaluate(verified_facts, active_policies)
        self.fsm.transition(
            SystemPhase.S4_TOPOLOGICAL_CASCADE, True, "cascade_evaluated"
        )

        target_cap = f"capabilities.{goal.domain}.ready"
        status, conf = eval_results.get(target_cap, (False, 0.0))

        if not status or conf < target_min:
            self.fsm.transition(
                SystemPhase.S5_REMEDIATION, True, "prerequisites_missing"
            )
            missing_by_strategy: dict[str, list[str]] = {}
            all_missing: list[str] = []
            target_strats = [
                s
                for s in self.arbiter.strategies.values()
                if s.target_capability == target_cap
                and not any(p in active_policies for p in s.disallowed_policies)
            ]
            for strat in target_strats:
                strat_missing = []
                for req in strat.required_nodes:
                    r_stat, r_c = eval_results.get(req, (False, 0.0))
                    if not r_stat or r_c < prereq_min:
                        strat_missing.append(req)
                        if req not in all_missing:
                            all_missing.append(req)
                missing_by_strategy[strat.strategy_id] = strat_missing

            unresolved = all_missing[0] if all_missing else target_cap
            rec_probes = self._resolve_leaf_probes(
                unresolved, eval_results, active_policies, prereq_min
            )
            return DirectiveToken(
                directive_type=DirectiveType.REMEDIATION,
                payload={
                    "phase": self.fsm.current_phase.value,
                    "goal_id": goal.goal_id,
                    "target_capability": target_cap,
                    "unresolved_node": unresolved,
                    "recommended_probe": rec_probes[0] if rec_probes else None,
                    "recommended_probes": rec_probes,
                    "missing_by_strategy": missing_by_strategy,
                    "compaction_recommended": journal_count >= int(bounds.get("journal_compaction_threshold", 500)),
                    "instruction": f"Обнаружен дефицит пререквизита: {unresolved}. Запустите соответствующий зонд или устраните дефицит.",
                },
                trace_id="supervisor_gap_remediation",
            )

        self.fsm.transition(SystemPhase.S6_SCAFFOLDING_ELEVATION, True, "target_ready")
        return DirectiveToken(
            directive_type=DirectiveType.SCAFFOLDING_TASK,
            payload={
                "phase": self.fsm.current_phase.value,
                "goal_id": goal.goal_id,
                "domain": goal.domain,
                "confidence": conf,
                "compaction_recommended": journal_count >= int(bounds.get("journal_compaction_threshold", 500)),
                "instruction": f"Базовый фундамент для '{goal.title}' полностью готов. Предложите пользователю развивающее задание или ZPD-квиз по теме (on-demand).",
                "utility_cause": goal.utility_cause,
            },
            trace_id="supervisor_scaffolding_elevation",
        )
