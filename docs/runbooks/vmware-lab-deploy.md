# Runbook: Развертывание изолированного стенда 3 ВМ в VMware Workstation (`Host-Only VMnet2`)
<!-- fidusys:dump-scope=content -->

> **Принцип M11:** все деструктивные эксперименты (ремонт BCD, DISM/SFC, инъекции реестра, анализ малвари) выполняются исключительно внутри гостевых ВМ в изолированной подсети `VMnet2` (`Host-Only`), без выхода в физическую LAN и без риска для хост-ОС.

## Пререквизиты

1. Проверить наличие VMware Workstation и `vmrun.exe`:
   - `python .fidusys/cli.py probe probe_vmware_version --auto`
   - `python .fidusys/cli.py probe probe_vmrun_available --auto`
2. Выполнить экспорт текущей сетевой конфигурации перед изменениями (`[MANUAL HOST EXECUTION ONLY]`, UAC):
   ```powershell
   & "C:\Program Files (x86)\VMware\VMware Workstation\vnetlib64.exe" -- export "D:\backup\vmnet_cfg.txt"; $LASTEXITCODE
   ```
   *(Напоминание: `vnetlib64.exe` возвращает `exit code 1` при успехе и `0` при ошибке.)*

## Шаг 1. Изолированная подсеть `VMnet2` (`Host-Only`, без внешнего шлюза)

1. В **Virtual Network Editor** (`Edit -> Virtual Network Editor...` -> `Change Settings`) создайте или выберите `VMnet2` в режиме `Host-only`.
2. Задайте подсеть `192.168.200.0` с маской `255.255.255.0`.
3. Снимите галку `Use local DHCP service` при использовании статической адресации (или настройте изолированный пул).
4. При максимальной изоляции снимите галку `Connect a host virtual adapter to this network` (либо оставьте включенной, если хост должен подключаться по RDP/SSH).

## Шаг 2. Подготовка базового образа и 3 ВМ

1. Установите **VMware Tools** на эталонную гостевую ВМ (проверка: `python .fidusys/cli.py probe probe_vmware_tools_status --auto`).
2. Привяжите виртуальные сетевые адаптеры 3 ВМ к `VMnet2` и задайте статические IP:
   - `VM1 (Win11-Repair)`: `192.168.200.10/24`
   - `VM2 (Win11-Client)`: `192.168.200.11/24`
   - `VM3 (Router/Audit)`: `192.168.200.12/24`
3. Создайте чистые эталонные снапшоты:
   ```powershell
   vmrun -T ws snapshot "C:\VMs\Win11-Repair\Win11-Repair.vmx" clean_base
   ```

## Шаг 3. Верификация изоляции и связности

- Проверить список запущенных ВМ и снапшотов: `python .fidusys/cli.py probe probe_vm_inventory --auto` и `probe_vm_snapshots`.
- Внутри гостя `VM1` убедиться, что `ping 192.168.200.11` проходит, а доступ во внешнюю физическую сеть отсутствует.
- Связанный узел UI: [Virtual Network Editor](../../APPS_GUI_GUIDES/vmware-ws/virtual-network-editor/index.md).
