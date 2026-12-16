import json
import os
import shutil
import sys
import tempfile
import unittest

FIDUSYS_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if FIDUSYS_DIR not in sys.path:
    sys.path.insert(0, FIDUSYS_DIR)

from core.chrono_engine import ChronoEngine
from core.kahn_arbiter import AcyclicInvariantArbiter, CyclicDependencyError
from core.models import (
    CapabilityNode,
    DirectiveType,
    EpistemicProbe,
    IngestionContext,
    ObservationSignal,
    ProbeDispatchContext,
    RealizationStrategy,
)
from core.reconciler import MultiAgentReconciler
from core.supervisor import TeleologicalSupervisor
from middleware.pipelines import (
    EphemeralTelemetryRingBuffer,
    InboundIngestionPipeline,
    OutboundProbeDispatchPipeline,
)


class TestFiduSysV32FullCertification(unittest.TestCase):
    def setUp(self):
        self.test_dir = tempfile.mkdtemp()
        self.db_path = os.path.join(self.test_dir, "test_chrono.db")
        self.manifest_path = os.path.join(self.test_dir, "test_manifest.json")
        self.engine = ChronoEngine(self.db_path)
        self.reconciler = MultiAgentReconciler(self.engine, self.manifest_path)
        self.arbiter = AcyclicInvariantArbiter()
        self.supervisor = TeleologicalSupervisor(self.engine, self.arbiter)

    def tearDown(self):
        shutil.rmtree(self.test_dir, ignore_errors=True)

    def test_01_teleological_primacy(self):
        directive = self.supervisor.evaluate_next_step()
        self.assertEqual(directive.directive_type, DirectiveType.GOAL_ELICITATION)

    def test_02_chrono_graph_commit_and_optimistic_lock(self):
        obs = ObservationSignal("workstation.env", "python", "3.13", "measured", 1.0)
        ok, v1, _ = self.engine.commit_observation(obs, 0)
        self.assertTrue(ok)
        self.assertEqual(v1, 1)
        ok_conf, _, err = self.engine.commit_observation(ObservationSignal("workstation.env", "python", "3.14", "measured", 1.0), 0)
        self.assertFalse(ok_conf)
        self.assertIn("OptimisticLockConflict", err)

    def test_03_kahn_arbiter_and_acyclicity(self):
        self.arbiter.register_capability(CapabilityNode("cap.a", "dom"))
        self.arbiter.register_capability(CapabilityNode("cap.b", "dom"))
        self.arbiter.register_strategy(RealizationStrategy("strat_a_to_b", "cap.b", ["cap.a"]))
        self.assertEqual(self.arbiter.verify_acyclicity_and_compile(), ["cap.a", "cap.b"])
        self.arbiter.register_strategy(RealizationStrategy("strat_cycle", "cap.a", ["cap.b"]))
        with self.assertRaises(CyclicDependencyError):
            self.arbiter.verify_acyclicity_and_compile()

    def test_04_ingestion_pipeline_sanitization_and_debounce(self):
        pipeline = InboundIngestionPipeline(EphemeralTelemetryRingBuffer(capacity=16))
        raw_dirty = "\x1b[32m```json\n{\"entity_id\":\"env\",\"attribute\":\"gcc\",\"value\":true,\"confidence\":1.0}\n```\x1b[0m"
        res1 = pipeline.execute(IngestionContext(raw_payload=raw_dirty))
        self.assertEqual(res1.entity_id, "env")
        self.assertFalse(res1.is_suppressed)
        res2 = pipeline.execute(IngestionContext(raw_payload=raw_dirty))
        self.assertTrue(res2.is_suppressed)

    def test_05_probe_safety_and_timeout(self):
        pipeline = OutboundProbeDispatchPipeline()
        res = pipeline.execute(ProbeDispatchContext(EpistemicProbe("bad", "bad", "rm -rf /", "ent", "attr"), {}, auto_terminal_allowed=True))
        self.assertIn("CRITICAL_SECURITY_VIOLATION", res.errors[0])

    def test_06_manifest_reconciliation_multiagent(self):
        self.engine.commit_observation(ObservationSignal("compiler", "ready", True, "measured", 1.0), 0)
        self.reconciler.export_canonical_manifest()
        with open(self.manifest_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        data["state"]["remote.tool"] = {"value": "v1", "confidence": 0.9, "source": "external", "version": 1}
        data["state_hash"] = MultiAgentReconciler.compute_canonical_hash(data["state"])
        with open(self.manifest_path, "w", encoding="utf-8") as f:
            json.dump(data, f)
        applied, _, _ = self.reconciler.reconcile_incoming_manifest()
        self.assertEqual(applied, 1)
        self.assertIn("remote.tool", self.engine.get_projection())

    def test_07_compaction_sanitation(self):
        for i in range(15):
            self.engine.commit_observation(ObservationSignal(f"counter_{i}", "val", i, "measured", 1.0), -1)
        self.assertTrue(self.engine.compact_journal_if_needed(threshold=10, keep=3))
        with self.engine.connection() as conn:
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM event_journal").fetchone()[0], 3)


def run_full_certification_suite() -> bool:
    suite = unittest.TestLoader().loadTestsFromTestCase(TestFiduSysV32FullCertification)
    return unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful()
