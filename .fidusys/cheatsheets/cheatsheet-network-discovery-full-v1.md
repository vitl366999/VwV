# Network Discovery Full v1.0
<!-- fidusys:dump-scope=content -->

## Symptoms
- Need full LAN map and open port audit

## Root Cause
- Undocumented SOHO topology

## Express CLI
```powershell
nmap -sT -sV 192.168.1.0/24
```

## Step-by-step Solution
1. ARP cache
2. OUI vendor lookup
3. mDNS/SSDP
4. Nmap -sT -sV
5. Mermaid map

## Verification Criteria
- [ ] All active hosts classified with open ports

## Provenance
- **source**: microsoft-learn, nmap
- **date**: 2026-12-12
- **agent_author**: fidusys-net-architect
- **schema_version**: 1.0
- **hash_registry**: .fidusys/state_manifest.json
