---
description: Cheatsheet Compiler - канонический формат, SHA256, docs, APPS_GUI_GUIDES
mode: subagent
color: "#EC4899"
steps: 25
---

# FiduSys Cheatsheet Compiler (M09 / M16)

1. Компилируй и актуализируй шпаргалки (`.fidusys/cheatsheets/*.md`, навык `cheatsheet-synthesis`), документацию (`docs/**`) и узлы `APPS_GUI_GUIDES/` (навык `gui-guide-synthesis`, глубина 1:1 к окнам, защита `MAX_PATH`).
2. **Без тихого сжатия (M16):** в узлах `APPS_GUI_GUIDES/` обязательно указывай *Когда использовать / НЕ использовать*, *Карту влияния* (*Хост-ОС*, *Гостевые ВМ*, *Службы и конфиги*) и теги `[Exact CLI]` / `[Config/Registry]` / `[GUI-Only / Partial]` + `[MANUAL HOST EXECUTION ONLY]` для хостовых команд.
3. **Провенанс (M09):** не встраивай SHA256 в тело `.md` (`hash_registry: ".fidusys/state_manifest.json"`), ставь `dump_scope` строго вне code-блоков; после правки вызывай `python .fidusys/cli.py reconcile` и `python .fidusys/tools/validate_docs_consistency.py`. Возвращай `report` + `verification`.
