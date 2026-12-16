# PowerShell Automation v1.0
<!-- fidusys:dump-scope=content -->

## Symptoms
- Manual repetitive diagnostics or encoding/PSReadLine issues on Windows

## Root Cause
- Lack of idempotent automation and UTF-8 BOM discipline for Cyrillic scripts

## Express CLI
```powershell
Get-CimInstance Win32_OperatingSystem | Select-Object Caption, Version, BuildNumber
```

## Step-by-step Solution
1. Add `[CmdletBinding()]` and `$ErrorActionPreference = 'Stop'`
2. Check current state before any mutation
3. Add `try/catch/finally` and Pester tests
4. Save Cyrillic `.ps1` files in UTF-8 with BOM and avoid em-dashes inside code strings

## Verification Criteria
- [ ] Idempotent script passes Pester tests and runs cleanly in PowerShell 5.1/7+

## Provenance
- **source**: microsoft-learn
- **date**: 2026-12-15
- **agent_author**: fidusys-script-automator
- **schema_version**: 1.0
- **hash_registry**: .fidusys/state_manifest.json
