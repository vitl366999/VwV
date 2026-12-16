---
name: vmware-lab-control
description: VMware Workstation lab control - vmrun CLI, vnetlib64, VMnet, snapshots
---

# VMware Lab Control Skill

- Агент: `fidusys-vm-orchestrator`.
- Команды `vmrun -T ws`: `list`, `start`, `stop`, `snapshot`, `listSnapshots`, `revertToSnapshot`, `runProgramInGuest`, `copyFileFromHostToGuest`.
- Управление виртуальными сетями Windows: `vnetlib64.exe` (`exit code 1` = успех, `0` = ошибка; требует `[MANUAL HOST EXECUTION ONLY]` и UAC при ручном запуске).
- Деструктивная практика выполняется строго внутри гостей ВМ (M11).
