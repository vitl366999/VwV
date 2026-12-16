# Windows BCD Repair v1.0
<!-- fidusys:dump-scope=content -->

## Symptoms
- Error `0xC000000F` on boot or missing BCD entry

## Root Cause
- Corrupted BCD store or EFI System Partition boot files

## Express CLI
```powershell
# [MANUAL HOST EXECUTION ONLY] / VM Guest WinRE Only (M11)
bcdboot C:\Windows /l ru-ru /s Z: /f UEFI
```

## Step-by-step Solution
1. Boot target VM (or recovery media) into WinRE (`[MANUAL HOST EXECUTION ONLY]`)
2. Assign temporary letter `Z:` to ESP via `diskpart` (read-only verify target volume first)
3. Run `bcdboot C:\Windows /l ru-ru /s Z: /f UEFI`
4. Verify boot entry with `bcdedit /enum`

## Verification Criteria
- [ ] `bcdedit /enum` shows `osdevice partition=C:` and target VM boots cleanly

## Provenance
- **source**: microsoft-learn
- **date**: 2026-12-15
- **agent_author**: fidusys-sys-diagnostician
- **schema_version**: 1.0
- **hash_registry**: .fidusys/state_manifest.json
