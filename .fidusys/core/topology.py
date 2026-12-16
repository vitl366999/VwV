"""Single Source of Truth (SSoT) for Kahn DAG Capabilities & Realization Strategies."""
from core.kahn_arbiter import AcyclicInvariantArbiter
from core.models import CapabilityNode, RealizationStrategy

CANONICAL_DOMAINS: tuple[str, ...] = (
    "python",
    "windows-repair",
    "network-discovery",
    "router-config",
    "vmware-lab",
    "automation-scripting",
    "cheatsheet-synthesis",
    "gui-guides",
)

CANONICAL_AGENTS: tuple[str, ...] = (
    "fidusys-supervisor",
    "fidusys-architect",
    "fidusys-reconciler",
    "fidusys-scaffolder",
    "fidusys-user-onboarding",
    "fidusys-sys-diagnostician",
    "fidusys-net-architect",
    "fidusys-vm-orchestrator",
    "fidusys-script-automator",
    "fidusys-cheatsheet-compiler",
)

STANDARD_CAPABILITIES = [
    ("workstation.runtime.python.ready", "python"),
    ("workstation.vcs.git.ready", "git"),
    ("workstation.storage.sqlite.ready", "sqlite"),
    ("workstation.os.windows.ready", "windows"),
    ("workstation.network.ready", "network"),
    ("capabilities.python.ready", "python"),
    ("capabilities.windows-repair.ready", "windows-repair"),
    ("capabilities.network-discovery.ready", "network"),
    ("capabilities.router-config.ready", "network"),
    ("capabilities.vmware-lab.ready", "vmware"),
    ("capabilities.automation-scripting.ready", "scripting"),
    ("capabilities.cheatsheet-synthesis.ready", "knowledge"),
    ("capabilities.gui-guides.ready", "gui-guides"),
    ("workstation.boot.bcd.ready", "windows"),
    ("workstation.boot.bcd.wmi_ready", "windows"),
    ("workstation.boot.bcd.accessible", "windows"),
    ("workstation.dism.healthy", "windows"),
    ("workstation.sfc.clean", "windows"),
    ("workstation.sysinternals.available", "windows"),
    ("workstation.network.adapters.ready", "network"),
    ("workstation.network.arp.populated", "network"),
    ("workstation.network.mdns.discovered", "network"),
    ("workstation.network.ssdp.discovered", "network"),
    ("workstation.nmap.available", "network"),
    ("workstation.router.keenetic.accessible", "network"),
    ("workstation.router.mikrotik.accessible", "network"),
    ("workstation.router.openwrt.accessible", "network"),
    ("workstation.vmware.workstation.installed", "vmware"),
    ("workstation.vmware.vmrun.available", "vmware"),
    ("workstation.vmware.vmnet.configured", "vmware"),
    ("workstation.runtime.powershell.ready", "scripting"),
    ("workstation.psmodules.core", "scripting"),
    ("workstation.python.packages.ready", "scripting"),
    ("workstation.software.inventoried", "knowledge"),
    ("workstation.gui_guides.structured", "gui-guides"),
]

STANDARD_STRATEGIES = [
    ("strat_python_standard", "capabilities.python.ready", ["workstation.runtime.python.ready"], 0.95),
    ("strat_win_repair_bcd", "capabilities.windows-repair.ready", ["workstation.os.windows.ready", "workstation.boot.bcd.accessible"], 0.95),
    ("strat_win_repair_dism", "capabilities.windows-repair.ready", ["workstation.os.windows.ready", "workstation.dism.healthy"], 0.95),
    ("strat_win_repair_sfc", "capabilities.windows-repair.ready", ["workstation.os.windows.ready", "workstation.sfc.clean"], 0.95),
    ("strat_win_repair_sysinternals", "capabilities.windows-repair.ready", ["workstation.os.windows.ready", "workstation.sysinternals.available"], 0.95),
    ("strat_bcd_admin", "workstation.boot.bcd.accessible", ["workstation.boot.bcd.ready"], 0.95),
    ("strat_bcd_wmi", "workstation.boot.bcd.accessible", ["workstation.boot.bcd.wmi_ready"], 0.90),
    ("strat_net_discovery_basic", "capabilities.network-discovery.ready", ["workstation.network.adapters.ready", "workstation.network.arp.populated"], 0.95),
    ("strat_net_discovery_full", "capabilities.network-discovery.ready", ["workstation.network.adapters.ready", "workstation.network.arp.populated", "workstation.network.mdns.discovered", "workstation.network.ssdp.discovered"], 0.95),
    ("strat_net_nmap_scan", "capabilities.network-discovery.ready", ["workstation.network.ready", "workstation.nmap.available"], 0.95),
    ("strat_router_keenetic", "capabilities.router-config.ready", ["workstation.network.ready", "workstation.router.keenetic.accessible"], 0.95),
    ("strat_router_mikrotik", "capabilities.router-config.ready", ["workstation.network.ready", "workstation.router.mikrotik.accessible"], 0.95),
    ("strat_router_openwrt", "capabilities.router-config.ready", ["workstation.network.ready", "workstation.router.openwrt.accessible"], 0.95),
    ("strat_vmware_basic", "capabilities.vmware-lab.ready", ["workstation.vmware.workstation.installed", "workstation.vmware.vmrun.available"], 0.95),
    ("strat_vmware_networked", "capabilities.vmware-lab.ready", ["workstation.vmware.workstation.installed", "workstation.vmware.vmrun.available", "workstation.vmware.vmnet.configured"], 0.95),
    ("strat_scripting_powershell", "capabilities.automation-scripting.ready", ["workstation.runtime.powershell.ready", "workstation.psmodules.core"], 0.95),
    ("strat_scripting_python", "capabilities.automation-scripting.ready", ["workstation.runtime.python.ready", "workstation.python.packages.ready"], 0.95),
    ("strat_cheatsheet_basic", "capabilities.cheatsheet-synthesis.ready", ["workstation.runtime.python.ready", "workstation.software.inventoried"], 0.95),
    ("strat_gui_guides_standard", "capabilities.gui-guides.ready", ["workstation.software.inventoried", "workstation.gui_guides.structured"], 0.95),
]

NODE_TO_PROBE_HINT = {
    "workstation.runtime.python.ready": "probe_python_env",
    "workstation.vcs.git.ready": "probe_git_cli",
    "workstation.storage.sqlite.ready": "probe_sqlite_integrity",
    "workstation.os.windows.ready": "probe_windows_ready",
    "workstation.boot.bcd.ready": "probe_bcd_status",
    "workstation.boot.bcd.wmi_ready": "probe_bcd_wmi",
    "workstation.dism.healthy": "probe_dism_health",
    "workstation.sfc.clean": "probe_sfc_integrity",
    "workstation.sysinternals.available": "probe_sysinternals_available",
    "workstation.network.ready": "probe_network_ready",
    "workstation.network.adapters.ready": "probe_network_adapters",
    "workstation.network.arp.populated": "probe_arp_table",
    "workstation.network.mdns.discovered": "probe_network_discovery_mdns",
    "workstation.network.ssdp.discovered": "probe_network_discovery_ssdp",
    "workstation.nmap.available": "probe_nmap_available",
    "workstation.router.keenetic.accessible": "probe_router_keenetic",
    "workstation.router.mikrotik.accessible": "probe_router_mikrotik",
    "workstation.router.openwrt.accessible": "probe_router_openwrt",
    "workstation.vmware.workstation.installed": "probe_vmware_version",
    "workstation.vmware.vmrun.available": "probe_vmrun_available",
    "workstation.vmware.vmnet.configured": "probe_vmnet_config",
    "workstation.runtime.powershell.ready": "probe_powershell_ready",
    "workstation.psmodules.core": "probe_powershell_modules",
    "workstation.python.packages.ready": "probe_python_packages",
    "workstation.software.inventoried": "probe_installed_software",
    "workstation.gui_guides.structured": "probe_gui_guides_structure",
}


def register_standard_topology(arbiter: AcyclicInvariantArbiter) -> None:
    for name, domain in STANDARD_CAPABILITIES:
        arbiter.register_capability(CapabilityNode(name, domain))
    for sid, target, reqs, decay in STANDARD_STRATEGIES:
        arbiter.register_strategy(RealizationStrategy(
            strategy_id=sid,
            target_capability=target,
            required_nodes=list(reqs),
            confidence_decay=decay,
        ))
