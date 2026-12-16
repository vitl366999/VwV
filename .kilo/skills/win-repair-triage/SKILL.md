---
name: win-repair-triage
description: Windows 11 repair triage - BCD, DISM, SFC, BSOD analysis, persistence audit
---

# Win Repair Triage Skill (M11)

- Агент: `fidusys-sys-diagnostician`.
1. **BCD (WinRE, `[MANUAL HOST EXECUTION ONLY]` / внутри ВМ):** `diskpart` -> назначить букву ESP -> `bcdboot C:\Windows /l ru-ru /s Z: /f UEFI` -> `bcdedit /enum`.
2. **DISM / SFC (внутри ВМ или elevated-проверка):** `DISM /Online /Cleanup-Image /CheckHealth` -> `/ScanHealth` -> `/RestoreHealth` -> `sfc /scannow`.
3. **BSOD:** `probe_bsod_minidumps` -> разбор minidump (`!analyze -v`).
4. **Persistence:** `autorunsc /accepteula -a * -c -h -s`, WMI `root\subscription`, IFEO, `AppInit_DLLs`.
