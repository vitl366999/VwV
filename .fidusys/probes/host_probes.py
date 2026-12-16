import os
import sys

from core.models import EpistemicProbe

_FIDUSYS_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_PROJECT_ROOT = os.path.dirname(_FIDUSYS_DIR)

PROBE_CATALOG = {
    "probe_python_env": EpistemicProbe(
        probe_id="probe_python_env",
        name="Python Runtime Probe",
        shell_command=f"\"{sys.executable}\" -c \"import sys, json; print(json.dumps({{'entity_id': 'workstation.runtime.python', 'attribute': 'ready', 'value': True, 'version': sys.version.split()[0], 'confidence': 1.0}}))\"",
        target_entity="workstation.runtime.python",
        target_attribute="ready",
    ),
    "probe_git_cli": EpistemicProbe(
        probe_id="probe_git_cli",
        name="Git Version Control Probe",
        shell_command=f"\"{sys.executable}\" -c \"import subprocess, json; res = subprocess.run(['git', '--version'], capture_output=True, text=True); print(json.dumps({{'entity_id': 'workstation.vcs.git', 'attribute': 'ready', 'value': (res.returncode == 0), 'version': res.stdout.strip(), 'confidence': 1.0}}))\"",
        target_entity="workstation.vcs.git",
        target_attribute="ready",
    ),
    "probe_sqlite_integrity": EpistemicProbe(
        probe_id="probe_sqlite_integrity",
        name="SQLite Engine Integrity Probe",
        shell_command=f"\"{sys.executable}\" -c \"import sqlite3, json; print(json.dumps({{'entity_id': 'workstation.storage.sqlite', 'attribute': 'ready', 'value': sqlite3.sqlite_version, 'confidence': 1.0}}))\"",
        target_entity="workstation.storage.sqlite",
        target_attribute="ready",
    ),
    "probe_gui_guides_structure": EpistemicProbe(
        probe_id="probe_gui_guides_structure",
        name="APPS_GUI_GUIDES Structure & Integrity Probe",
        shell_command=f"\"{sys.executable}\" -c \"import sys; sys.path.insert(0, r'{_FIDUSYS_DIR}'); from probes.gui_probes import run_probe; print(run_probe(r'{_PROJECT_ROOT}'))\"",
        target_entity="workstation.gui_guides",
        target_attribute="structured",
    ),
}

from .windows.os_probes import WINDOWS_OS_PROBES

PROBE_CATALOG.update(WINDOWS_OS_PROBES)

from .windows.network_probes import WINDOWS_NETWORK_PROBES

PROBE_CATALOG.update(WINDOWS_NETWORK_PROBES)

from .windows.repair_probes import WINDOWS_REPAIR_PROBES

PROBE_CATALOG.update(WINDOWS_REPAIR_PROBES)

from .windows.vmware_probes import VMWARE_PROBES

PROBE_CATALOG.update(VMWARE_PROBES)

from .windows.software_probes import SOFTWARE_UI_PROBES

PROBE_CATALOG.update(SOFTWARE_UI_PROBES)
