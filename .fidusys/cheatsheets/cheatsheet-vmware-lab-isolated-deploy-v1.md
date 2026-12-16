# VMware Lab Isolated Deploy v1.0
<!-- fidusys:dump-scope=content -->

## Symptoms
- Need 3-VM isolated testbed for safe OS/network experiments (M11)

## Root Cause
- Manual lab setup overhead and risk of leaking traffic to physical LAN

## Express CLI
```powershell
vmrun -T ws snapshot "C:\VMs\Win11\Win11.vmx" clean_base
```

## Step-by-step Solution
1. Prepare golden image with VMware Tools installed
2. Configure `VMnet2` as Host-Only without DHCP (`[MANUAL HOST EXECUTION ONLY]` via Virtual Network Editor or `vnetlib64.exe`, where `exit code 1 = success`)
3. Assign static IPs `192.168.200.10-12/24` across 3 guest VMs
4. Create clean base snapshots (`clean_base`) and verify via `docs/runbooks/vmware-lab-deploy.md`

## Verification Criteria
- [ ] Inter-VM ping succeeds (`192.168.200.10` <-> `.11`), host/LAN isolated

## Provenance
- **source**: vmware-docs
- **date**: 2026-12-15
- **agent_author**: fidusys-vm-orchestrator
- **schema_version**: 1.0
- **hash_registry**: .fidusys/state_manifest.json
