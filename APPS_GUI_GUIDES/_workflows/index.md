---
title: "Сквозные сценарии (Workflows / MOC)"
doc_id: "gui-workflows-index"
author_agent: "fidusys-cheatsheet-compiler"
hash_registry: ".fidusys/state_manifest.json"
status: "active"
dump_scope: content
---

# Сквозные сценарии работы через GUI и CLI (Diataxis: How-to)

Слой `_workflows/` объединяет отдельные окна UI-дерева в законченные инженерные сценарии.

| Сценарий | Затрагиваемые окна | Связанный Runbook |
| :--- | :--- | :--- |
| Изолированный стенд 3 ВМ на `Host-Only` (`VMnet2`) без шлюза для безопасной практики ремонта ОС | [Virtual Network Editor](../vmware-ws/virtual-network-editor/index.md) | [vmware-lab-deploy.md](../../docs/runbooks/vmware-lab-deploy.md) |
