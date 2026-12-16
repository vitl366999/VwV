---
name: router-soho-config
description: SOHO router configuration - Keenetic, MikroTik, OpenWrt, TP-Link recipes
---

# Router SOHO Config Skill

- Агент: `fidusys-net-architect`.
- Выделенные DAG-зонды (`probe_router_*` в `.fidusys/core/topology.py`) доступны для **Keenetic**, **MikroTik RouterOS** и **OpenWrt** (`uci` / LuCI); для **TP-Link** и прочих SOHO используйте общие L2/L3-зонды и пошаговые рецепты `APPS_GUI_GUIDES/`.
- Всегда запрашивайте артефакты проверки (`ipconfig /all`, `Test-NetConnection`, `nmap -sT`, скриншоты WebUI) по одному шагу за ход (M15).
