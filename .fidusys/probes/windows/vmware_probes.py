from core.models import EpistemicProbe

VMWARE_PROBES = {
    "probe_vmware_version": EpistemicProbe(
        probe_id="probe_vmware_version",
        name="VMware Workstation Version Probe",
        shell_command=r"""powershell -NoProfile -Command "[Console]::OutputEncoding=[Text.Encoding]::UTF8; $vm = Get-Item 'C:\Program Files (x86)\VMware\VMware Workstation\vmware.exe' -ErrorAction SilentlyContinue; if ($vm) { $vi = $vm.VersionInfo; $obj = [PSCustomObject]@{entity_id='workstation.vmware.workstation'; attribute='installed'; value=$true; version=$vi.ProductVersion; path=$vm.FullName; confidence=1.0} } else { $obj = [PSCustomObject]@{entity_id='workstation.vmware.workstation'; attribute='installed'; value=$false; confidence=1.0} }; $obj | ConvertTo-Json -Compress -Depth 4" """,
        target_entity="workstation.vmware.workstation",
        target_attribute="installed",
    ),
    "probe_vmrun_available": EpistemicProbe(
        probe_id="probe_vmrun_available",
        name="vmrun CLI Availability Probe",
        shell_command=r"""powershell -NoProfile -Command "[Console]::OutputEncoding=[Text.Encoding]::UTF8; $vr = Get-Command 'vmrun.exe' -ErrorAction SilentlyContinue; if (-not $vr -and (Test-Path 'C:\Program Files (x86)\VMware\VMware Workstation\vmrun.exe')) { $vr = Get-Item 'C:\Program Files (x86)\VMware\VMware Workstation\vmrun.exe' }; if ($vr) { $p = if ($vr.Source) { $vr.Source } else { $vr.FullName }; $out = (& $p -v 2>&1 | Select-Object -First 1) -join ''; $obj = [PSCustomObject]@{entity_id='workstation.vmware.vmrun'; attribute='available'; value=$true; path=$p; version_output=$out; confidence=1.0} } else { $obj = [PSCustomObject]@{entity_id='workstation.vmware.vmrun'; attribute='available'; value=$false; confidence=1.0} }; $obj | ConvertTo-Json -Compress -Depth 4" """,
        target_entity="workstation.vmware.vmrun",
        target_attribute="available",
    ),
    "probe_vm_inventory": EpistemicProbe(
        probe_id="probe_vm_inventory",
        name="VM Inventory Probe (vmrun list)",
        shell_command=r"""powershell -NoProfile -Command "[Console]::OutputEncoding=[Text.Encoding]::UTF8; $out = & vmrun list 2>&1; $vms = @($out | Select-Object -Skip 1 | Where-Object {$_ -match '\.vmx$'} | ForEach-Object { $_.Trim() }); [PSCustomObject]@{entity_id='vmware.vms'; attribute='inventory'; value=@{count=$vms.Count; paths=$vms}; confidence=1.0} | ConvertTo-Json -Compress -Depth 5" """,
        target_entity="vmware.vms",
        target_attribute="inventory",
    ),
    "probe_vmnet_config": EpistemicProbe(
        probe_id="probe_vmnet_config",
        name="VMnet Virtual Networks Configuration Probe",
        shell_command=r"""powershell -NoProfile -Command "[Console]::OutputEncoding=[Text.Encoding]::UTF8; $nets = @(Get-NetAdapter -Name '*VMware*' -ErrorAction SilentlyContinue | Select-Object Name, InterfaceDescription, Status, MacAddress, LinkSpeed, ifIndex); $nat = Get-Content 'C:\ProgramData\VMware\vmnetnat.conf' -ErrorAction SilentlyContinue; [PSCustomObject]@{entity_id='workstation.vmware.vmnet'; attribute='configured'; value=($nets.Count -gt 0); adapters=@($nets | ForEach-Object { @{name=$_.Name; desc=$_.InterfaceDescription; status=$_.Status.ToString(); mac=$_.MacAddress; speed=$_.LinkSpeed; index=$_.ifIndex} }); nat_conf=($nat -join ([string][char]10)); confidence=1.0} | ConvertTo-Json -Compress -Depth 5" """,
        target_entity="workstation.vmware.vmnet",
        target_attribute="configured",
    ),
    "probe_vmware_tools_status": EpistemicProbe(
        probe_id="probe_vmware_tools_status",
        name="VMware Tools Status in Guests Probe",
        shell_command=r"""powershell -NoProfile -Command "[Console]::OutputEncoding=[Text.Encoding]::UTF8; $vms = & vmrun list 2>&1 | Select-Object -Skip 1 | Where-Object {$_ -match '\.vmx$'}; $results = @(); foreach ($vmx in $vms) { $ip = (& vmrun -T ws getGuestIPAddress $vmx.Trim() -wait 2>&1) -join ''; $tools = (& vmrun -T ws checkToolsState $vmx.Trim() 2>&1) -join ''; $results += @{vmx=$vmx.Trim(); ip=$ip.Trim(); tools=$tools.Trim()} }; [PSCustomObject]@{entity_id='vmware.guests'; attribute='tools_ip'; value=$results; confidence=1.0} | ConvertTo-Json -Compress -Depth 5" """,
        target_entity="vmware.guests",
        target_attribute="tools_ip",
    ),
    "probe_vm_snapshots": EpistemicProbe(
        probe_id="probe_vm_snapshots",
        name="VM Snapshots Inventory Probe",
        shell_command=r"""powershell -NoProfile -Command "[Console]::OutputEncoding=[Text.Encoding]::UTF8; $vms = & vmrun list 2>&1 | Select-Object -Skip 1 | Where-Object {$_ -match '\.vmx$'}; $results = @(); foreach ($vmx in $vms) { $snaps = & vmrun -T ws listSnapshots $vmx.Trim() 2>&1; $results += @{vmx=$vmx.Trim(); snapshots=@($snaps | Select-Object -Skip 1 | ForEach-Object { $_.Trim() })} }; [PSCustomObject]@{entity_id='vmware.snapshots'; attribute='inventory'; value=$results; confidence=1.0} | ConvertTo-Json -Compress -Depth 5" """,
        target_entity="vmware.snapshots",
        target_attribute="inventory",
    ),
}
