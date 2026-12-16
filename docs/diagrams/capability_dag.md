# Capability DAG (SSoT: `.fidusys/core/topology.py`)

- **Размер графа:** `35` узлов способностей, `19` стратегий реализации, `8` целевых доменов (`CANONICAL_DOMAINS`), `100%` покрытие листьев зондами в `PROBE_CATALOG` / `NODE_TO_PROBE_HINT`.
- **Формула и резолвер (`kahn_arbiter.py`, `supervisor.py`):** `total_conf = product(req_confidences) * strategy.confidence_decay` (порог пререквизитов `0.7`, цели `0.75` в `.fidusys/config.json`). Выведенная стратегия не занижает более высокую измеренную уверенность узла; для промежуточных узлов (напр., `workstation.boot.bcd.accessible`) `TeleologicalSupervisor._resolve_leaf_probes()` рекурсивно вычисляет конкретный `recommended_probe`.
- **Адаптер фактов и телеметрия (`supervisor.py`, `service.py`):** в `verified_facts` засчитываются `True`, ненулевые числа, непустые позитивные строки и непустые словари/списки; дополнительные поля зондов сохраняются как `<attribute>_meta`.

```mermaid
flowchart LR
    Py["workstation.runtime.python.ready"] --> CapPy["capabilities.python.ready"]
    Win["workstation.os.windows.ready"] --> CapWin["capabilities.windows-repair.ready"]
    Bcd["workstation.boot.bcd.ready / wmi_ready"] --> BcdAcc["workstation.boot.bcd.accessible"] --> CapWin
    DismSfc["workstation.dism.healthy / sfc.clean / sysinternals"] --> CapWin
    NetAdp["workstation.network.adapters.ready + arp.populated"] --> CapNet["capabilities.network-discovery.ready"]
    NetRdy["workstation.network.ready"] --> CapNet
    NetRdy --> CapRtr["capabilities.router-config.ready"]
    Rtr["router.{keenetic,mikrotik,openwrt}.accessible"] --> CapRtr
    Vm["vmware.workstation.installed + vmrun.available"] --> CapVm["capabilities.vmware-lab.ready"]
    Ps["runtime.powershell.ready + psmodules.core"] --> CapAuto["capabilities.automation-scripting.ready"]
    Py --> CapAuto
    Sw["workstation.software.inventoried"] --> CapCs["capabilities.cheatsheet-synthesis.ready"]
    Py --> CapCs
    Sw --> CapGui["capabilities.gui-guides.ready"]
    Gui["workstation.gui_guides.structured"] --> CapGui
```
