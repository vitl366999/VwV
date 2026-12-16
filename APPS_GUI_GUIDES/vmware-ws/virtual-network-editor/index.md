---
title: "Virtual Network Editor"
app: "VMware Workstation Pro"
version_observed: "26.0.1"
ui_depth: 1
ui_path: "Edit -> Virtual Network Editor..."
executable: "vmnetcfg.exe (Win) / vmware-netcfg (Linux)"
requires_admin: "Partial (View + NAT/DHCP inspect = User; Add/Remove/Modify = Admin/UAC)"
os_scope: ["Windows", "Linux"]
parent: "../index.md"
planned_children:
  - "add-network/index.md"
  - "rename-network/index.md"
  - "automatic-settings/index.md"
  - "nat-settings/index.md"
  - "dhcp-settings/index.md"
doc_id: "gui-vmware-vnet-editor"
author_agent: "fidusys-cheatsheet-compiler"
source_type: "verified-docs (pending local screenshot in ../_assets/vnet-editor-readonly.png)"
hash_registry: ".fidusys/state_manifest.json"
status: "draft"
dump_scope: content
---

# Virtual Network Editor

> [Каталог](../../index.md) > [VMware Workstation Pro](../index.md) > **Virtual Network Editor**

## 1. Назначение и контекст окна

**Virtual Network Editor (`vmnetcfg.exe`)** — центральный редактор виртуальных коммутаторов и сетевых адаптеров (`VMnet0`–`VMnet19`) в VMware Workstation Pro `26.0.1`. Управляет режимами изоляции (`Bridged`, `NAT`, `Host-only`), привязкой к хостовому виртуальному адаптеру, подсетями, локальным DHCP и параметрами NAT.

> [!IMPORTANT] **Права и безопасность (M11):** На Windows утилита открывается в режиме **Read-Only** без UAC. Для модификации требуется повышение прав через кнопку **`Change Settings`** (щит UAC). Команды `vnetlib64.exe` и `vmware-networks` ниже изменяют сетевой стек хоста и помечены `[MANUAL HOST EXECUTION ONLY]`. Для перевода узла в `verified` вставьте скриншот в `APPS_GUI_GUIDES/vmware-ws/_assets/vnet-editor-readonly.png` и добавьте `source_ref: "../_assets/vnet-editor-readonly.png"`.

```mermaid
flowchart LR
    VNE["Virtual Network Editor"] --> Add["Add Network... (pending)"]
    VNE --> Ren["Rename Network... (pending)"]
    VNE --> Auto["Automatic Settings... (pending)"]
    VNE --> NAT["NAT Settings... (pending)"]
    VNE --> DHCP["DHCP Settings... (pending)"]
```

---

## 2. Матрица состояний и доступности

| Состояние / Режим | Активные элементы | Заблокированные элементы | Причина и как разблокировать |
| :--- | :--- | :--- | :--- |
| **Read-Only (без UAC, выбрана `VMnet8` NAT)** | Список сетей, **`NAT Settings...`**, **`DHCP Settings...`**, **`Change Settings`**, **`Cancel`**, **`Help`** | `Add Network...`, `Remove Network`, `Rename Network...`, радиокнопки `Bridged`/`NAT`/`Host-only`, `Bridged to:`, `Automatic Settings...`, чекбоксы адаптера и DHCP, `Subnet IP`, `Subnet mask`, `Restore Defaults`, `Import...`, `Export...`, `OK`, `Apply` | Баннер: *Administrator privileges are required to modify the network configuration.* Нажать **`Change Settings`** (UAC) или запустить `vmnetcfg.exe` от имени администратора. |
| **Elevated + `Bridged`** | `Bridged to:` dropdown, **`Automatic Settings...`**, `Add/Remove/Rename`, `Import/Export`, `Restore Defaults`, `OK/Apply/Cancel` | `NAT Settings...`, `DHCP Settings...`, оба чекбокса, `Subnet IP`, `Subnet mask` | В режиме моста ВМ получает IP напрямую из физической LAN. |
| **Elevated + `NAT`** | **`NAT Settings...`**, чекбокс `Connect a host virtual adapter...`, чекбокс `Use local DHCP...`, **`DHCP Settings...`** (если DHCP включен), `Subnet IP`, `Subnet mask` | `Bridged to:`, `Automatic Settings...` | Для NAT доступны маршрутизация с общим IP хоста и локальный DHCP. |
| **Elevated + `Host-only`** | Чекбокс `Connect a host virtual adapter...`, чекбокс `Use local DHCP...`, **`DHCP Settings...`** (если DHCP включен), `Subnet IP`, `Subnet mask` | `Bridged to:`, `Automatic Settings...`, `NAT Settings...` | Полная изоляция от внешней сети. |

---

## 3. Навигационные переходы (Дочерние папки — Уровень 2)

| Элемент UI | Условие активности | Что открывает | Статус | Планируемый путь |
| :--- | :--- | :--- | :--- | :--- |
| **`Add Network...`** | Elevated | Выбор нового номера `VMnet` | `pending screenshot` | `add-network/index.md` |
| **`Rename Network...`** | Elevated + выбрана сеть | Изменение отображаемого имени сети | `pending screenshot` | `rename-network/index.md` |
| **`Automatic Settings...`** | Elevated + `Bridged` (`Automatic`) | Список физических NIC для авто-моста | `pending screenshot` | `automatic-settings/index.md` |
| **`NAT Settings...`** | Режим `NAT` (в т.ч. в Read-Only) | Шлюз, проброс TCP/UDP портов, DNS, MTU | `pending screenshot` | `nat-settings/index.md` |
| **`DHCP Settings...`** | `NAT`/`Host-only` + включен DHCP (в т.ч. в Read-Only) | Диапазон IP-пула, время аренды, broadcast | `pending screenshot` | `dhcp-settings/index.md` |

---

## 4. Активные элементы текущего окна

### 4.1. Таблица сетей (`Name | Type | External Connection | Host Connection | DHCP | Subnet Address`)

- **Назначение:** отображает виртуальные коммутаторы (например, `VMnet8 | NAT | NAT | Connected | Enabled | 192.168.120.0`) и задаёт контекст панели `VMnet Information`.
- **Ветвления (`Если -> То`):** выбор строки переключает контролы ниже под параметры выбранной сети; стандартные `VMnet0` (Bridged) и `VMnet8` (NAT) управляются осторожно, пользовательские `VMnet2`–`VMnet7` подходят для изолированных стендов.
- **Когда использовать / НЕ использовать:** использовать для аудита подсетей перед созданием стенда; не путать статус `Connected` в таблице со связностью внутри гостевой ОС (там нужен отдельный тест `ping` / `Test-Connection`).
- **Карта влияния:** не меняет конфигурацию сама по себе (read-only выбор).
- **CLI (`[GUI-Only / Partial]` + read-only аудит хост-адаптеров):**

```powershell
Get-NetAdapter -Name "*VMware*" | Select-Object Name, InterfaceDescription, Status, MacAddress
```

### 4.2. Кнопка **`Remove Network`**

- **Назначение:** удаляет выбранную виртуальную сеть `VMnet`.
- **Ветвления (`Если -> То`):** активна только после повышения прав (`Change Settings`) и выбора удаляемого `VMnet`; удаляет виртуальный свитч, хостовый адаптер и секцию DHCP/NAT для этой сети.
- **Когда использовать / НЕ использовать:** использовать при очистке временных лабораторных сетей; НЕ использовать при запущенных ВМ, привязанных к этому `VMnet` (гость потеряет сетевой интерфейс).
- **Карта влияния:**
  - *Хост-ОС:* удаляется виртуальный адаптер `VMware Network Adapter VMnetX` и маршруты этой подсети.
  - *Гостевые ВМ:* vNIC в конфигурации `.vmx` (`ethernet0.vnet = "VMnetX"`) теряют связь до переназначения.
  - *Службы и конфиги:* обновляется реестр VMnetLib / `vmnetdhcp.conf` / `vmnetnat.conf` (или `/etc/vmware/networking`), перезапускаются службы `VMware DHCP Service` и `VMware NAT Service`.
- **CLI `[Exact CLI]` (`[MANUAL HOST EXECUTION ONLY]`):**

```powershell
# Windows: vnetlib64.exe не пишет в stdout; exit code 1 = успех, 0 = ошибка!
(Start-Process -FilePath "C:\Program Files (x86)\VMware\VMware Workstation\vnetlib64.exe" -ArgumentList "--","remove","adapter","vmnet2" -Wait -PassThru).ExitCode
```

```bash
# Linux [Config/Registry]: удалить строки VNET_2_* из /etc/vmware/networking и перезапустить службы
sudo vmware-networks --stop && sudo vmware-networks --start
```

### 4.3. Секция `VMnet Information`: Режим (`Bridged` / `NAT` / `Host-only`) и `Bridged to:`

- **Назначение:** определяет топологическую границу изоляции между физической LAN, хост-ОС и гостевыми ВМ.
- **Ветвления (`Если -> То`):**
  - *`Bridged`:* активируется список `Bridged to:` (и `Automatic Settings...`), блокируются NAT/DHCP/Subnet поля. ВМ получает IP напрямую от физического роутера.
  - *`NAT`:* активируются `NAT Settings...`, чекбоксы хост-адаптера и DHCP, поля `Subnet IP`/`Subnet mask`. ВМ выходят в интернет через IP хоста (`VMware NAT Service`), но изолированы от прямых входящих подключений из LAN.
  - *`Host-only`:* `NAT Settings...` блокируется; доступна внутренняя связь только между ВМ (и хостом, если включён хост-адаптер).
- **Когда использовать / НЕ использовать:** для практики ремонта ОС, анализа малвари и экспериментов с собственным DHCP/роутером в ВМ используйте **строго `Host-only`**; НЕ используйте `Bridged` для ненадёжных стендов или тестовых DHCP-серверов (положите реальную домашнюю/офисную сеть).
- **Карта влияния:**
  - *Хост-ОС:* при `Bridged` подключается `VMware Bridge Protocol` к физическому NIC; при `NAT`/`Host-only` маршрутизация идёт через виртуальные интерфейсы хоста.
  - *Гостевые ВМ:* меняется шлюз по умолчанию, видимость L2 broadcast (ARP/DHCP/mDNS) и выход во внешнюю сеть.
  - *Службы и конфиги:* переключаются режимы в `VMnetLib` / `/etc/vmware/networking` и привязки служб `VMnetBridge` / `VMware NAT Service`.
- **CLI `[Exact CLI]` / `[Config/Registry]` (`[MANUAL HOST EXECUTION ONLY]`):**

```powershell
# Windows: создание/подключение виртуального адаптера (тип настраивается в реестре VMnetLib или через GUI)
& "C:\Program Files (x86)\VMware\VMware Workstation\vnetlib64.exe" -- add adapter vmnet2
```

```bash
# Linux: параметры VNET_2_* в /etc/vmware/networking + перезапуск
sudo vmware-networks --stop && sudo vmware-networks --start
```

### 4.4. Чекбокс **`Connect a host virtual adapter to this network`**

- **Назначение:** подключает или отключает виртуальный сетевой интерфейс на самой хост-ОС (`VMware Network Adapter VMnetX`).
- **Ветвления (`Если -> То`):** если галка снята — хост-ОС не получает IP в подсети `VMnetX`, но ВМ внутри этого `VMnetX` продолжают общаться между собой (максимальная изоляция «ВМ ↔ ВМ» без выхода на хост).
- **Когда использовать / НЕ использовать:** отключайте для максимально изолированных стендов тестирования малвари или конфликтных подсетей; оставляйте включённым, когда нужно подключаться с хоста к ВМ по RDP/SSH/HTTP.
- **Карта влияния:**
  - *Хост-ОС:* интерфейс `VMware Network Adapter VMnetX` появляется или исчезает в `Get-NetAdapter` / таблице маршрутизации хоста.
  - *Гостевые ВМ:* теряют или получают доступ к IP хоста в этой подсети (для `NAT` интернет при этом может идти через `VMware NAT Service`, но прямой доступ к хосту по виртуальному NIC закрывается).
  - *Службы и конфиги:* флаг виртуального адаптера в `VMnetLib` / `VNET_X_VIRTUAL_ADAPTER` в `/etc/vmware/networking`.
- **CLI `[Exact CLI]` (`[MANUAL HOST EXECUTION ONLY]`):**

```powershell
& "C:\Program Files (x86)\VMware\VMware Workstation\vnetlib64.exe" -- enable adapter vmnet8
& "C:\Program Files (x86)\VMware\VMware Workstation\vnetlib64.exe" -- disable adapter vmnet8
```

```bash
# Linux [Config/Registry]: answer VNET_8_VIRTUAL_ADAPTER yes|no в /etc/vmware/networking
sudo vmware-networks --stop && sudo vmware-networks --start
```

### 4.5. Чекбокс **`Use local DHCP service to distribute IP address to VMs`**

- **Назначение:** включает встроенный `VMware DHCP Service` для выбранной подсети и разблокирует кнопку `DHCP Settings...`.
- **Ветвления (`Если -> То`):** при включении ВМ получают IP автоматически из пула VMware; при снятии галки кнопка `DHCP Settings...` блокируется и адреса нужно задавать вручную (или внешним DHCP в ВМ).
- **Когда использовать / НЕ использовать:** включайте для типовых ВМ в `NAT`/`Host-only`; **отключайте**, если запускаете собственный DHCP-сервер (Windows Server, `dnsmasq`, виртуальный SOHO-роутер) внутри стенда, чтобы избежать конфликта двух DHCP.
- **Карта влияния:**
  - *Хост-ОС:* служба `VMware DHCP Service` слушает заданный виртуальный интерфейс.
  - *Гостевые ВМ:* при снятии галки новые ВМ без статики получат APIPA (`169.254.x.x`).
  - *Службы и конфиги:* `vmnetdhcp.conf` (или `VNET_X_DHCP` в `/etc/vmware/networking`).
- **CLI `[Exact CLI]` / `[Config/Registry]` (`[MANUAL HOST EXECUTION ONLY]`):**

```powershell
# Windows: exit code 1 = успех, 0 = ошибка
& "C:\Program Files (x86)\VMware\VMware Workstation\vnetlib64.exe" -- enable dhcp vmnet8; $LASTEXITCODE
& "C:\Program Files (x86)\VMware\VMware Workstation\vnetlib64.exe" -- disable dhcp vmnet8; $LASTEXITCODE
```

```bash
# Linux [Config/Registry]: answer VNET_8_DHCP yes|no в /etc/vmware/networking
sudo vmware-networks --stop && sudo vmware-networks --start
```

### 4.6. Поля **`Subnet IP`** и **`Subnet mask`**

- **Назначение:** задают адрес и маску подсети для `NAT` или `Host-only` (наблюдаемое значение для `VMnet8`: `192.168.120.0` / `255.255.255.0`).
- **Ветвления (`Если -> То`):** смена подсети требует пересчёта адреса хост-адаптера (`.1`), NAT-шлюза (`.2`) и границ пула DHCP.
- **Когда использовать / НЕ использовать:** меняйте при конфликте с физической LAN/VPN или при разделении стендов (`192.168.200.0/24`); НЕ выбирайте подсети, пересекающиеся с домашним роутером или корпоративным VPN.
- **Карта влияния:**
  - *Хост-ОС:* меняется IP на `VMware Network Adapter VMnetX` и маршрут подсети в `Get-NetRoute`.
  - *Гостевые ВМ:* статические IP гостей и проброшенные порты NAT перестанут работать до обновления под новую подсеть.
  - *Службы и конфиги:* `vmnetdhcp.conf`, `vmnetnat.conf` / `VNET_X_HOSTONLY_SUBNET` в `/etc/vmware/networking`.
- **CLI `[Exact CLI]` / `[Config/Registry]` (`[MANUAL HOST EXECUTION ONLY]`):**

```powershell
# Windows: после смены адреса и маски обязательно обновить NAT и DHCP (exit code 1 = успех)
& "C:\Program Files (x86)\VMware\VMware Workstation\vnetlib64.exe" -- set vnet vmnet8 addr 192.168.120.0; $LASTEXITCODE
& "C:\Program Files (x86)\VMware\VMware Workstation\vnetlib64.exe" -- set vnet vmnet8 mask 255.255.255.0; $LASTEXITCODE
& "C:\Program Files (x86)\VMware\VMware Workstation\vnetlib64.exe" -- update nat vmnet8; $LASTEXITCODE
& "C:\Program Files (x86)\VMware\VMware Workstation\vnetlib64.exe" -- update dhcp vmnet8; $LASTEXITCODE
```

```bash
# Linux [Config/Registry]: правка VNET_8_HOSTONLY_SUBNET / VNET_8_HOSTONLY_NETMASK в /etc/vmware/networking
sudo vmware-networks --stop && sudo vmware-networks --start
```

### 4.7. Кнопка **`Change Settings`** (UAC)

- **Назначение:** перезапускает `vmnetcfg.exe` с правами администратора через UAC, переводя окно из режима `Read-Only` в режим редактирования.
- **Ветвления (`Если -> То`):** при подтверждении UAC разблокируются `Add/Remove/Rename`, выбор режима сети, чекбоксы, `Subnet IP/Mask`, `Import/Export`, `Restore Defaults`, `OK`/`Apply`; при отказе в UAC окно остаётся в `Read-Only` (доступен только просмотр `NAT Settings...` и `DHCP Settings...`).
- **Когда использовать / НЕ использовать:** использовать только когда действительно нужно изменить виртуальную топологию; НЕ повышать права для обычного просмотра текущих настроек NAT/DHCP.
- **Карта влияния:**
  - *Хост-ОС:* запускается повышенный процесс `vmnetcfg.exe` (требует администратора хоста).
  - *Гостевые ВМ:* не влияет до нажатия `Apply`/`OK`.
  - *Службы и конфиги:* не меняет файлы до подтверждения изменений.
- **CLI (`[GUI-Only / Partial]`):** на Linux утилита запускается вручную через `sudo vmware-netcfg` (`[MANUAL HOST EXECUTION ONLY]`).

### 4.8. Кнопки **`Export...`**, **`Import...`**, **`Restore Defaults`**

- **Назначение:** резервное копирование (`Export...`), восстановление (`Import...`) и полный сброс сетевой конфигурации VMware (`Restore Defaults`).
- **Ветвления (`Если -> То`):** `Export...`/`Import...` открывают нативный диалог выбора файла ОС; `Restore Defaults` сбрасывает все пользовательские сети к заводскому состоянию (`VMnet0` Auto-Bridged, `VMnet1` Host-only, `VMnet8` NAT).
- **Когда использовать / НЕ использовать:** обязательно делайте `Export...` перед экспериментами с топологией; применяйте `Restore Defaults` только при критической поломке виртуальных адаптеров (уничтожит ваши пользовательские `VMnet2`–`VMnet19` и пробросы портов NAT).
- **Карта влияния:**
  - *Хост-ОС:* пересоздаются виртуальные адаптеры `VMware Network Adapter VMnetX` и сбрасываются их IP/маршруты.
  - *Гостевые ВМ:* запущенные ВМ теряют связность и привязку к удалённым пользовательским `VMnetX`.
  - *Службы и конфиги:* полностью перезаписываются `VMnetLib` в реестре, `vmnetnat.conf`, `vmnetdhcp.conf` (на Linux — `/etc/vmware/networking`), перезапускаются сетевые службы VMware.
- **CLI `[Exact CLI]` / `[Config/Registry]` (`[MANUAL HOST EXECUTION ONLY]`):**

```powershell
# Windows: экспорт и импорт конфигурации (exit code 1 = успех, 0 = ошибка)
& "C:\Program Files (x86)\VMware\VMware Workstation\vnetlib64.exe" -- export "D:\backup\vmnet_cfg.txt"; $LASTEXITCODE
& "C:\Program Files (x86)\VMware\VMware Workstation\vnetlib64.exe" -- import "D:\backup\vmnet_cfg.txt"; $LASTEXITCODE
```

```bash
# Linux [Config/Registry]: резервная копия каталога /etc/vmware/
sudo cp -a /etc/vmware /root/vmware-net-backup
```

---

## 5. Фиксация, откат и выход (`OK`, `Apply`, `Cancel`, `Help`)

- **`Apply`:** немедленно применяет изменения, перезапускает `VMware NAT Service` и `VMware DHCP Service`, оставляя окно открытым.
- **`OK`:** применяет изменения и закрывает окно.
- **`Cancel`:** отменяет неподтверждённые изменения с момента последнего `Apply` и закрывает окно.
- **`Help`:** открывает локальную справку VMware Workstation.

> [!CAUTION] **Критично (Разрыв сети и код возврата `vnetlib64.exe`):** Нажатие `Apply`/`OK` или вызов `vnetlib64.exe` кратковременно сбрасывает виртуальные интерфейсы хоста. При автоматизации на Windows помните: **`vnetlib64.exe` возвращает код `1` при успехе и `0` при ошибке**.

---

## 6. Связанные сценарии, профиль практики и проверка ZPD

- **Сценарии лаборатории (`_workflows/`):** [Изолированный стенд 3 ВМ на `VMnet2` (`Host-Only`)](../../_workflows/index.md) — базовая среда для безопасной отработки ремонта Windows 11 (`bcdboot`, `DISM`, `Sysinternals`) и экспериментов с локальными сетями без риска для хоста (M11).
- **Проверка знаний (`_learning/`):** [Учебный трек GUI-гайдов](../../_learning/index.md) — одношаговый квиз `L1 -> L2 -> L3` (по 1 вопросу за шаг через `/fidusys-gui-quiz` или `@fidusys-scaffolder`).
- **Связанный Runbook:** `docs/runbooks/vmware-lab-deploy.md`.
