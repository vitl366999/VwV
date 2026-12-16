import argparse
import json
import os
import sqlite3
import sys

FIDUSYS_DIR = os.path.dirname(os.path.abspath(__file__))
if FIDUSYS_DIR not in sys.path:
    sys.path.insert(0, FIDUSYS_DIR)

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass

from core.agent_delegation import ZpdColumn
from core.chrono_engine import ChronoEngine
from core.kahn_arbiter import AcyclicInvariantArbiter
from core.reconciler import MultiAgentReconciler
from core.service import FiduSysService
from core.supervisor import TeleologicalSupervisor
from core.topology import register_standard_topology
from probes.host_probes import PROBE_CATALOG


def setup_environment() -> tuple[
    ChronoEngine, AcyclicInvariantArbiter, MultiAgentReconciler, TeleologicalSupervisor
]:
    engine = ChronoEngine()
    arbiter = AcyclicInvariantArbiter()
    register_standard_topology(arbiter)
    reconciler = MultiAgentReconciler(engine)
    supervisor = TeleologicalSupervisor(engine, arbiter)
    return engine, arbiter, reconciler, supervisor


def load_active_policies(engine: ChronoEngine) -> dict[str, bool]:
    return FiduSysService(engine=engine).load_active_policies()


def main():
    parser = argparse.ArgumentParser(
        description="FiduSys CLI Interface (v3.2-FIDUSYS-OMNI-STRATIFIED)"
    )
    subparsers = parser.add_subparsers(dest="command")

    subparsers.add_parser("status", help="Показать актуальное состояние и активную цель")
    subparsers.add_parser("next-step", help="Вычислить следующую директиву телеологического супервизора")
    subparsers.add_parser("reconcile", help="Сверка state_manifest.json и индексация SHA256 знаний")

    probe_parser = subparsers.add_parser("probe", help="Запуск диагностического зонда")
    probe_parser.add_argument("probe_id", choices=sorted(PROBE_CATALOG.keys()))
    probe_parser.add_argument("--auto", action="store_true", help="Разрешить запуск в терминале")

    goal_parser = subparsers.add_parser("set-goal", help="Установить активную телеологическую цель")
    goal_parser.add_argument("goal_id")
    goal_parser.add_argument("domain")
    goal_parser.add_argument("title")
    goal_parser.add_argument("utility_cause")

    policy_parser = subparsers.add_parser("set-policy", help="Включить/выключить пользовательскую политику")
    policy_parser.add_argument("policy_key")
    policy_parser.add_argument("--enabled", choices=["true", "false"], default="true")
    policy_parser.add_argument("--rationale", default="")

    obs_parser = subparsers.add_parser("commit-observation", help="Записать наблюдение в ChronoEngine")
    obs_parser.add_argument("--entity_id", required=True)
    obs_parser.add_argument("--attribute", required=True)
    obs_parser.add_argument("--value", required=True)
    obs_parser.add_argument(
        "--source",
        default="user_declared",
        choices=["measured", "user_declared", "inferred", "external"],
    )
    obs_parser.add_argument("--confidence", type=float, default=0.8)
    obs_parser.add_argument("--expected_version", type=int, default=-1)

    zpd_list_p = subparsers.add_parser("zpd-list", help="Показать ZPD-очередь и уровень мастерства")
    zpd_list_p.add_argument("--user_id", default="user_primary")

    zpd_add_p = subparsers.add_parser("zpd-add", help="Добавить ZPD-задачу в BACKLOG")
    zpd_add_p.add_argument("--task_id", required=True)
    zpd_add_p.add_argument("--goal_id", required=True)
    zpd_add_p.add_argument("--domain", required=True)
    zpd_add_p.add_argument("--title", required=True)
    zpd_add_p.add_argument("--utility_cause", required=True)
    zpd_add_p.add_argument("--zpd_level", type=int, default=1)
    zpd_add_p.add_argument("--agent", default="fidusys-scaffolder")

    zpd_move_p = subparsers.add_parser("zpd-move", help="Переместить ZPD-задачу по колонкам Kanban")
    zpd_move_p.add_argument("--task_id", required=True)
    zpd_move_p.add_argument("--column", required=True, choices=[c.value for c in ZpdColumn])

    zpd_done_p = subparsers.add_parser("zpd-complete", help="Завершить ZPD-задачу и обновить mastery_score")
    zpd_done_p.add_argument("--task_id", required=True)
    zpd_done_p.add_argument("--skill_name", required=True)
    zpd_done_p.add_argument("--reflection", required=True)
    zpd_done_p.add_argument("--zpd_level", type=int, default=1)
    zpd_done_p.add_argument("--mastery", type=float, default=0.8)
    zpd_done_p.add_argument("--artifact", default=None)
    zpd_done_p.add_argument("--user_id", default="user_primary")

    subparsers.add_parser("test", help="Запустить комплекс валидации и тестов")
    subparsers.add_parser("compact", help="Компактация журнала событий")

    args = parser.parse_args()
    if not args.command:
        parser.print_help()
        return

    engine, arbiter, reconciler, supervisor = setup_environment()
    service = FiduSysService(engine=engine, arbiter=arbiter, reconciler=reconciler, supervisor=supervisor)
    if args.command not in ("test", "zpd-list"):
        reconciler.reconcile_incoming_manifest()

    if args.command == "status":
        print(json.dumps(service.get_status(), indent=2, ensure_ascii=False))

    elif args.command == "next-step":
        print(json.dumps(service.next_step(), indent=2, ensure_ascii=False))

    elif args.command == "reconcile":
        print(json.dumps(service.reconcile(), indent=2, ensure_ascii=False))

    elif args.command == "set-goal":
        try:
            ok, detail = service.set_goal(args.goal_id, args.domain, args.title, args.utility_cause)
            if not ok:
                print(f"ERROR: {detail}", file=sys.stderr)
                sys.exit(1)
            print(f"Goal '{args.goal_id}' activated with UtilityCause: {detail}")
        except sqlite3.Error as e:
            print(f"DB ERROR: {e}", file=sys.stderr)
            sys.exit(1)

    elif args.command == "set-policy":
        res = service.set_policy(args.policy_key, args.enabled == "true", args.rationale)
        print(json.dumps(res, ensure_ascii=False))

    elif args.command == "commit-observation":
        try:
            parsed_val = json.loads(args.value)
        except Exception:
            parsed_val = args.value
        res = service.commit_observation(
            args.entity_id, args.attribute, parsed_val, args.source, args.confidence, args.expected_version
        )
        print(json.dumps(res, indent=2, ensure_ascii=False))
        sys.exit(0 if res["success"] else 1)

    elif args.command == "zpd-list":
        print(json.dumps(service.zpd_list(args.user_id), indent=2, ensure_ascii=False))

    elif args.command == "zpd-add":
        res = service.zpd_add(
            args.task_id, args.goal_id, args.domain, args.title, args.utility_cause, args.zpd_level, args.agent
        )
        print(json.dumps(res, ensure_ascii=False))

    elif args.command == "zpd-move":
        res = service.zpd_move(args.task_id, args.column)
        print(json.dumps(res, ensure_ascii=False))
        sys.exit(0 if res["success"] else 1)

    elif args.command == "zpd-complete":
        res = service.zpd_complete(
            args.task_id, args.skill_name, args.reflection, args.zpd_level, args.mastery, args.artifact, args.user_id
        )
        print(json.dumps(res, ensure_ascii=False))
        sys.exit(0 if res["success"] else 1)

    elif args.command == "probe":
        res = service.run_probe(args.probe_id, auto=args.auto)
        if res["status"] == "FALLBACK":
            print(res["prompt"])
        elif res["status"] == "SUCCESS":
            print(f"PROBE SUCCESS: Committed {res['entity']}.{res['attribute']} (v={res['version']})")
        else:
            print(f"PROBE INGESTION WARNING: {res.get('errors') or 'Suppressed by debounce'}")

    elif args.command == "test":
        from tests.test_suite import run_full_certification_suite
        sys.exit(0 if run_full_certification_suite() else 1)

    elif args.command == "compact":
        print(json.dumps(service.compact(), indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
