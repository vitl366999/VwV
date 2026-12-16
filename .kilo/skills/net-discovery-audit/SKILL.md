---
name: net-discovery-audit
description: Network discovery and audit - ARP, mDNS, SSDP, Nmap, topology mapping
---

# Net Discovery Audit Skill

- Агент: `fidusys-net-architect`.
- PowerShell 7+: `1..254 | ForEach-Object -Parallel { Test-Connection "192.168.1.$_" -Count 1 -TimeoutSeconds 1 -Quiet | Out-Null } -ThrottleLimit 50`
- PowerShell 5.1+: `Get-NetNeighbor -AddressFamily IPv4 | Where-Object { $_.State -in @('Reachable','Stale') }`
- mDNS: `Resolve-DnsName -Name "_services._dns-sd._udp.local" -Type PTR -ErrorAction SilentlyContinue`
- Nmap (MCP `ask`, без прав админа): `nmap -sn 192.168.1.0/24` или `nmap -sT -sV 192.168.1.0/24`.
