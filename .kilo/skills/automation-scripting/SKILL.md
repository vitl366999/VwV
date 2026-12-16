---
name: automation-scripting
description: Automation scripting - PowerShell, Python, Bash idempotent templates
---

# Automation Scripting Skill

- **PowerShell:** `[CmdletBinding()]`, `$ErrorActionPreference = 'Stop'`, `try/catch/finally`, проверка состояния до мутации; скрипты с кириллицей сохраняйте в UTF-8 с BOM без длинных тире внутри кода.
- **Python 3.13+:** `pathlib.Path`, `dataclasses`, type hints, `logging`, UTF-8 (`LF`, без BOM), `unittest` и `py_compile`.
- **Bash:** `set -euo pipefail`, `trap cleanup EXIT`.
