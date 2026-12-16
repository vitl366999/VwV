# Network Discovery v1.0
<!-- fidusys:dump-scope=content -->

## Symptoms
- Unknown LAN devices

## Root Cause
- Missing L2/L3 inventory

## Express CLI
```powershell
Get-NetNeighbor -AddressFamily IPv4 | Where-Object { $_.State -eq 'Reachable' }
```

## Step-by-step Solution
1. Get-NetAdapter
2. Ping sweep
3. Get-NetNeighbor
4. Resolve-DnsName mDNS
5. nmap -sn

## Verification Criteria
- [ ] Inventory table with IP, MAC, state

## Provenance
- **source**: microsoft-learn
- **date**: 2026-12-12
- **agent_author**: fidusys-net-architect
- **schema_version**: 1.0
- **hash_registry**: .fidusys/state_manifest.json
