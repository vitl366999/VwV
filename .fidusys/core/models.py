import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class SystemPhase(str, Enum):
    S0_UNINITIALIZED = "S0_UNINITIALIZED"
    S1_TELEOLOGY_ALIGNMENT = "S1_TELEOLOGY_ALIGNMENT"
    S2_RECONCILING = "S2_RECONCILING"
    S3_EPISTEMIC_PROBING = "S3_EPISTEMIC_PROBING"
    S4_TOPOLOGICAL_CASCADE = "S4_TOPOLOGICAL_CASCADE"
    S5_REMEDIATION = "S5_REMEDIATION"
    S6_SCAFFOLDING_ELEVATION = "S6_SCAFFOLDING_ELEVATION"
    S7_COMPACTING = "S7_COMPACTING"


class DirectiveType(str, Enum):
    GOAL_ELICITATION = "GOAL_ELICITATION"
    PROBE_DISPATCH = "PROBE_DISPATCH"
    REMEDIATION = "REMEDIATION"
    SCAFFOLDING_TASK = "SCAFFOLDING_TASK"
    STABLE_AWAIT = "STABLE_AWAIT"


@dataclass
class TeleologicalGoal:
    goal_id: str
    domain: str
    title: str
    utility_cause: str
    status: str = "ACTIVE"
    created_at: float = field(default_factory=time.time)


@dataclass
class UserPolicy:
    policy_key: str
    is_enabled: bool
    rationale: str


@dataclass
class CapabilityNode:
    name: str
    domain: str
    is_active: bool = False
    confidence: float = 0.0
    prerequisites: list[str] = field(default_factory=list)


@dataclass
class RealizationStrategy:
    strategy_id: str
    target_capability: str
    required_nodes: list[str]
    disallowed_policies: list[str] = field(default_factory=list)
    confidence_decay: float = 0.95


@dataclass
class ObservationSignal:
    entity_id: str
    attribute: str
    value: Any
    source: str = "measured"
    confidence: float = 1.0
    trace_id: str = field(default_factory=lambda: f"tr_{int(time.time() * 1000)}")


@dataclass
class StateProjectionItem:
    entity_id: str
    attribute: str
    value: Any
    confidence: float
    source: str
    version: int
    updated_at: float


@dataclass
class DirectiveToken:
    directive_type: DirectiveType
    payload: dict[str, Any]
    trace_id: str
    created_at: float = field(default_factory=time.time)


@dataclass
class EpistemicProbe:
    probe_id: str
    name: str
    shell_command: str
    target_entity: str
    target_attribute: str
    timeout_ms: int = 5000
    parser_rule: str = "json"


@dataclass
class IngestionContext:
    raw_payload: str
    entity_id: str = ""
    attribute: str = ""
    value: Any = None
    source: str = "measured"
    confidence: float = 1.0
    trace_id: str = ""
    metadata: dict[str, Any] = field(default_factory=dict)
    is_suppressed: bool = False
    suppression_count: int = 0
    errors: list[str] = field(default_factory=list)


@dataclass
class ProbeDispatchContext:
    probe: EpistemicProbe
    user_policies: dict[str, bool]
    auto_terminal_allowed: bool
    command_script: str = ""
    output_payload: str = ""
    exit_code: int = 0
    is_timed_out: bool = False
    fallback_prompt: str = ""
    errors: list[str] = field(default_factory=list)
