---
name: sysinternals-autoruns
description: Sysinternals autoruns/sigcheck/tcpvcon audit (aligned to Microsoft Learn CLI)
---

# Sysinternals Autoruns Skill (Microsoft Learn Verified)

- Агент: `fidusys-sys-diagnostician` (через MCP `sysinternals` или CLI).
- **Autorunsc:** `autorunsc.exe /accepteula -a * -c -h -s > autoruns.csv` (`-c` CSV, `-ct` TSV, `-x` XML, `-h` хеши, `-s` проверка подписей, `-m` скрыть Microsoft; флагов `-json`, `-t`, `-w` не существует, `-z <systemroot>` только для офлайн-образа).
- **Sigcheck:** `sigcheck.exe /accepteula -s -i C:\Path` (`-s` рекурсия папок, `-i` каталог/подписант, `-a` расширенная версия; `-r` отключает проверку CRL, `-v` запрос в VirusTotal).
- **Tcpvcon:** `tcpvcon.exe /accepteula -a -c -n` (`-a` все endpoints, `-c` CSV, `-n` без DNS-резолва; флага `-e` не существует).
- **Psservice:** на хосте разрешен только read-only режим `query` (M11).
