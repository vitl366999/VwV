# Router Config SOHO v1.0
<!-- fidusys:dump-scope=content -->

## Symptoms
- Unsegmented SOHO LAN or unknown gateway configuration

## Root Cause
- Default router settings (Keenetic, MikroTik RouterOS, OpenWrt, TP-Link)

## Express CLI
```powershell
nmap -sn 192.168.1.0/24
```

## Step-by-step Solution
1. Identify default gateway (`Get-NetRoute -DestinationPrefix '0.0.0.0/0'`) and run `probe_router_*`
2. Configure static DHCP leases for lab/infrastructure hosts
3. Enable Guest/IoT VLAN isolation
4. Configure DoH/DoT encrypted DNS upstream
5. Export router backup configuration before applying changes

## Verification Criteria
- [ ] Guest network isolated, DoH/DoT active, `Test-NetConnection` and `nmap -sT` verified

## Provenance
- **source**: vendor-docs
- **date**: 2026-12-15
- **agent_author**: fidusys-net-architect
- **schema_version**: 1.0
- **hash_registry**: .fidusys/state_manifest.json
