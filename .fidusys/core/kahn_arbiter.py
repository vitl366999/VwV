from collections import deque

from core.config_loader import get_bounds
from core.models import CapabilityNode, RealizationStrategy


class CyclicDependencyError(Exception):
    pass


class AcyclicInvariantArbiter:
    def __init__(self):
        self.nodes: dict[str, CapabilityNode] = {}
        self.strategies: dict[str, RealizationStrategy] = {}

    def register_capability(self, node: CapabilityNode):
        self.nodes[node.name] = node

    def register_strategy(self, strategy: RealizationStrategy):
        self.strategies[strategy.strategy_id] = strategy

    def verify_acyclicity_and_compile(self) -> list[str]:
        in_degree: dict[str, int] = {name: 0 for name in self.nodes}
        adj_list: dict[str, list[str]] = {name: [] for name in self.nodes}

        for strat in self.strategies.values():
            target = strat.target_capability
            if target not in in_degree:
                continue
            for req in strat.required_nodes:
                if req in adj_list:
                    adj_list[req].append(target)
                    in_degree[target] += 1

        queue: deque = deque(node for node, deg in in_degree.items() if deg == 0)
        topological_order: list[str] = []

        while queue:
            curr = queue.popleft()
            topological_order.append(curr)
            for neighbor in adj_list.get(curr, []):
                in_degree[neighbor] -= 1
                if in_degree[neighbor] == 0:
                    queue.append(neighbor)

        if len(topological_order) != len(self.nodes):
            unresolved = [n for n, deg in in_degree.items() if deg > 0]
            raise CyclicDependencyError(
                f"FATAL DAG CYCLE DETECTED in nodes: {unresolved}"
            )

        return topological_order

    def cascade_evaluate(
        self,
        verified_facts: dict[str, tuple[bool, float]],
        active_user_policies: set[str],
    ) -> dict[str, tuple[bool, float]]:
        prereq_min = float(get_bounds().get("prereq_confidence_min", 0.7))
        order = self.verify_acyclicity_and_compile()
        results: dict[str, tuple[bool, float]] = {}

        for name in order:
            if name in verified_facts:
                results[name] = verified_facts[name]
            else:
                results[name] = (False, 0.0)

        for name in order:
            applicable_strategies = [
                s for s in self.strategies.values() if s.target_capability == name
            ]
            if not applicable_strategies:
                continue

            best_status = False
            best_conf = 0.0

            for strat in applicable_strategies:
                if any(p in active_user_policies for p in strat.disallowed_policies):
                    continue

                req_ready = True
                req_conf_product = 1.0
                for req in strat.required_nodes:
                    r_status, r_conf = results.get(req, (False, 0.0))
                    if not r_status or r_conf < prereq_min:
                        req_ready = False
                        break
                    req_conf_product *= r_conf

                if req_ready:
                    total_conf = req_conf_product * strat.confidence_decay
                    if total_conf > best_conf:
                        best_status = True
                        best_conf = total_conf

            if best_status and (
                not results[name][0] or round(best_conf, 3) > results[name][1]
            ):
                results[name] = (True, round(best_conf, 3))

        return results
