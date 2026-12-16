# VMware Lab Setup v1.0
<!-- fidusys:dump-scope=content -->

## Symptoms
- Need isolated practice lab before running destructive triage

## Root Cause
- Host-level destructive practice violates M11 safety policy

## Express CLI
```powershell
vmrun -T ws list
```

## Step-by-step Solution
1. Verify VMware Workstation & `vmrun` (`probe_vmware_version`, `probe_vmrun_available`)
2. Create Host-Only `VMnet2` (`[MANUAL HOST EXECUTION ONLY]`, UAC via `Change Settings`)
3. Install VMware Tools inside guest VM
4. Create clean snapshot via `vmrun -T ws snapshot`

## Verification Criteria
- [ ] `vmrun list` shows VMs, `clean_base` snapshot exists

## Provenance
- **source**: vmware-docs
- **date**: 2026-12-15
- **agent_author**: fidusys-vm-orchestrator
- **schema_version**: 1.0
- **hash_registry**: .fidusys/state_manifest.json
