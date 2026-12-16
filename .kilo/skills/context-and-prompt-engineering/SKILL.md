---
name: context-and-prompt-engineering
description: Context and prompt engineering - 12-vector audits, nested format standards, M15/M16 pre-output size gates, and authoring discipline
---

# Context & Prompt Engineering Skill (M12, M15, M16)

- **12-векторный аудит:** топология зависимостей, FSM, контракты хендоффа, форматы данных, токен-бюджет, разделение ролей, семантика, уязвимости/кодировки. Подробно: `references/audit-and-formats.md`.
- **Иерархия форматов:**
  - Верхнеуровневые `<xml>` границы + `Markdown-KV` внутри для сложных инженерных спецификаций (макс. 2-3 уровня вложенности).
  - YAML frontmatter + краткий чеклист для агентов, навыков и команд.
  - Машинные контракты/схемы: строгий `JSON`. Конфигурации: `JSONC`.
- **Обязательные операционные ворота (SSoT: `rules/01_meanings_matrix.md`):**
  - **Pre-Output Size Gate (M16):** при прогнозе ответа `> 3,500` токенов (`> 12 KB`) дроби на `[PART K/N]` с явным якорем стыка `<!-- JOIN_ANCHOR: K -> K+1 -->` и инструкцией склейки; без тихого сжатия.
  - **Pre-Response Critique & Alternatives Gate (M15):** сравни `>= 2` альтернатив до ответа, оцени edge-cases (кодировка Windows, права).
  - **Autonomous Reconnaissance Gate (M06):** собери локальные данные через read-only инструменты (`read`, `glob`, `grep`, `fidusys_probe`, CLI) до дозапроса у человека.
  - **Mandatory JIT Grounding (M09):** сверяй внешние CLI/API/схемы с официальными мануалами (`microsoft-learn`, `context7`, `exa-search`, `websearch`).
  - **Recursive Step Decomposition (M15):** дроби шаг рекурсивно при высоком риске дрейфа.
  - **Closed Telemetry Loop:** фиксируй статус отклика (`SUCCESS | PARTIAL | ERROR | UI_MISMATCH`).
