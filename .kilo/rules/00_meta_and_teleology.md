# 00_meta_and_teleology.md: Мета-инварианты и телеологическое ядро

- **Телеологическое первенство (M01/M02):** Любые технические действия, зонды и делегирование заблокированы, пока в `teleological_goals` нет записи `ACTIVE` с `len(utility_cause.strip()) >= 10`. Активация новой цели переводит предыдущую в `ARCHIVED` и обновляет `.fidusys/state_manifest.json`.
- **8 канонических доменов целей:** `python`, `windows-repair`, `network-discovery`, `router-config`, `vmware-lab`, `automation-scripting`, `cheatsheet-synthesis`, `gui-guides`.
- **Инварианты движка:**
  1. Ацикличность Kahn DAG (`O(V+E)`, `CyclicDependencyError` при цикле, M04).
  2. Append-only `event_journal` + оптимистическая блокировка версий в `.fidusys/chrono_state.db` (M03).
  3. Двухконтурное исполнение зондов (`Auto 5s -> Fallback JSON`, M06) при строгой защите хоста (M11).
  4. **Прагматический фильтр:** не модифицируйте рабочий детерминированный код (`.fidusys/core/**`, `middleware/**`) без измеримой выгоды в токенах, надёжности, ясности или изоляции ролей.
