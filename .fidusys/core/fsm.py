from core.models import SystemPhase


class ExperientialSpaceFSM:
    ALLOWED_TRANSITIONS = {
        SystemPhase.S0_UNINITIALIZED: [SystemPhase.S1_TELEOLOGY_ALIGNMENT],
        SystemPhase.S1_TELEOLOGY_ALIGNMENT: [
            SystemPhase.S1_TELEOLOGY_ALIGNMENT,
            SystemPhase.S2_RECONCILING,
            SystemPhase.S3_EPISTEMIC_PROBING,
        ],
        SystemPhase.S2_RECONCILING: [
            SystemPhase.S1_TELEOLOGY_ALIGNMENT,
            SystemPhase.S3_EPISTEMIC_PROBING,
            SystemPhase.S4_TOPOLOGICAL_CASCADE,
        ],
        SystemPhase.S3_EPISTEMIC_PROBING: [
            SystemPhase.S1_TELEOLOGY_ALIGNMENT,
            SystemPhase.S4_TOPOLOGICAL_CASCADE,
            SystemPhase.S5_REMEDIATION,
        ],
        SystemPhase.S4_TOPOLOGICAL_CASCADE: [
            SystemPhase.S1_TELEOLOGY_ALIGNMENT,
            SystemPhase.S5_REMEDIATION,
            SystemPhase.S6_SCAFFOLDING_ELEVATION,
        ],
        SystemPhase.S5_REMEDIATION: [
            SystemPhase.S1_TELEOLOGY_ALIGNMENT,
            SystemPhase.S3_EPISTEMIC_PROBING,
        ],
        SystemPhase.S6_SCAFFOLDING_ELEVATION: [SystemPhase.S1_TELEOLOGY_ALIGNMENT],
        SystemPhase.S7_COMPACTING: [
            SystemPhase.S0_UNINITIALIZED,
            SystemPhase.S1_TELEOLOGY_ALIGNMENT,
            SystemPhase.S2_RECONCILING,
            SystemPhase.S3_EPISTEMIC_PROBING,
            SystemPhase.S4_TOPOLOGICAL_CASCADE,
            SystemPhase.S5_REMEDIATION,
            SystemPhase.S6_SCAFFOLDING_ELEVATION,
        ],
    }

    def __init__(self, initial_phase: SystemPhase = SystemPhase.S0_UNINITIALIZED):
        self.current_phase = initial_phase
        self.previous_phase: SystemPhase | None = None
        self.history: list[tuple[SystemPhase, SystemPhase, str]] = []

    def transition(
        self, target_phase: SystemPhase, guard_condition: bool, reason: str = ""
    ) -> bool:
        if not guard_condition:
            return False

        if target_phase == SystemPhase.S7_COMPACTING:
            prev = self.current_phase
            self.previous_phase = prev
            self.current_phase = SystemPhase.S7_COMPACTING
            self.history.append((prev, SystemPhase.S7_COMPACTING, reason))
            return True

        if target_phase in self.ALLOWED_TRANSITIONS.get(self.current_phase, []):
            prev = self.current_phase
            self.previous_phase = prev
            self.current_phase = target_phase
            self.history.append((prev, target_phase, reason))
            if len(self.history) > 100:
                self.history = self.history[-100:]
            return True

        return False

    def complete_compaction(self):
        if (
            self.current_phase == SystemPhase.S7_COMPACTING
            and self.previous_phase is not None
        ):
            prev = self.current_phase
            restored = self.previous_phase
            self.current_phase = restored
            self.previous_phase = None
            self.history.append((prev, restored, "compaction_complete"))
