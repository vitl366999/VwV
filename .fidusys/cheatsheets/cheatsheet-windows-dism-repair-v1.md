# Windows DISM/SFC Repair v1.0
<!-- fidusys:dump-scope=content -->

## Symptoms
- Component store corruption or `sfc /scannow` integrity errors

## Root Cause
- Corrupted WinSxS files or system binaries

## Express CLI
```powershell
# [MANUAL HOST EXECUTION ONLY] / VM Guest Only (M11)
DISM /Online /Cleanup-Image /RestoreHealth; sfc /scannow
```

## Step-by-step Solution
1. Open elevated prompt inside target VM (or read-only triage via `probe_dism_health` / `probe_sfc_integrity`)
2. Run `CheckHealth` then `ScanHealth`
3. Run `DISM /Online /Cleanup-Image /RestoreHealth` (`[MANUAL HOST EXECUTION ONLY]` on host)
4. Run `sfc /scannow`

## Verification Criteria
- [ ] DISM reports no component store corruption and SFC reports no integrity violations

## Provenance
- **source**: microsoft-learn
- **date**: 2026-12-15
- **agent_author**: fidusys-sys-diagnostician
- **schema_version**: 1.0
- **hash_registry**: .fidusys/state_manifest.json
