from core.models import EpistemicProbe

WINDOWS_OS_PROBES = {
    "probe_windows_version": EpistemicProbe(
        probe_id="probe_windows_version",
        name="Windows Version Probe",
        shell_command=r"""powershell -NoProfile -Command "[Console]::OutputEncoding=[Text.Encoding]::UTF8; $os = Get-CimInstance Win32_OperatingSystem; $cs = Get-CimInstance Win32_ComputerSystem; [PSCustomObject]@{entity_id='workstation.os.windows'; attribute='version'; value=($os.Caption + ' ' + $os.Version + ' (Build ' + $os.BuildNumber + ')'); architecture=$os.OSArchitecture; manufacturer=$cs.Manufacturer; model=$cs.Model; confidence=1.0} | ConvertTo-Json -Compress" """,
        target_entity="workstation.os.windows",
        target_attribute="version",
    ),
    "probe_windows_ready": EpistemicProbe(
        probe_id="probe_windows_ready",
        name="Windows OS Ready Probe",
        shell_command=r"""powershell -NoProfile -Command "[Console]::OutputEncoding=[Text.Encoding]::UTF8; $os=Get-CimInstance Win32_OperatingSystem; [PSCustomObject]@{entity_id='workstation.os.windows'; attribute='ready'; value=$true; version=($os.Caption+' '+$os.Version+' (Build '+$os.BuildNumber+')'); architecture=$os.OSArchitecture; confidence=1.0} | ConvertTo-Json -Compress" """,
        target_entity="workstation.os.windows",
        target_attribute="ready",
    ),
    "probe_powershell_ready": EpistemicProbe(
        probe_id="probe_powershell_ready",
        name="PowerShell Runtime Ready Probe",
        shell_command=r"""powershell -NoProfile -Command "[Console]::OutputEncoding=[Text.Encoding]::UTF8; [PSCustomObject]@{entity_id='workstation.runtime.powershell'; attribute='ready'; value=$true; version=$PSVersionTable.PSVersion.ToString(); edition=$PSVersionTable.PSEdition; confidence=1.0} | ConvertTo-Json -Compress" """,
        target_entity="workstation.runtime.powershell",
        target_attribute="ready",
    ),
    "probe_wmi_access": EpistemicProbe(
        probe_id="probe_wmi_access",
        name="WMI/CIM Access Probe",
        shell_command=r"""powershell -NoProfile -Command "[Console]::OutputEncoding=[Text.Encoding]::UTF8; $p=Get-CimInstance Win32_Processor|Select-Object -First 1; [PSCustomObject]@{entity_id='workstation.wmi.cim'; attribute='accessible'; value=($null -ne $p); processor=$p.Name; cores=$p.NumberOfCores; confidence=1.0} | ConvertTo-Json -Compress" """,
        target_entity="workstation.wmi.cim",
        target_attribute="accessible",
    ),
    "probe_registry_access": EpistemicProbe(
        probe_id="probe_registry_access",
        name="Registry Access Probe",
        shell_command=r"""powershell -NoProfile -Command "[Console]::OutputEncoding=[Text.Encoding]::UTF8; $v=(Get-ItemProperty 'HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion').CurrentBuild; [PSCustomObject]@{entity_id='workstation.registry.hklm'; attribute='accessible'; value=($null -ne $v); current_build=$v; confidence=1.0} | ConvertTo-Json -Compress" """,
        target_entity="workstation.registry.hklm",
        target_attribute="accessible",
    ),
    "probe_services_status": EpistemicProbe(
        probe_id="probe_services_status",
        name="Key Windows Services Probe",
        shell_command=r"""powershell -NoProfile -Command "[Console]::OutputEncoding=[Text.Encoding]::UTF8; $names='wuauserv','w32time','dhcp','dnscache','EventLog','Winmgmt'; $svc=Get-Service -Name $names -ErrorAction SilentlyContinue|Select-Object Name,Status,StartType; [PSCustomObject]@{entity_id='workstation.services.windows'; attribute='status'; value=($svc|ForEach-Object{@{name=$_.Name; status=$_.Status.ToString(); start_type=$_.StartType.ToString()}}); confidence=1.0} | ConvertTo-Json -Compress -Depth 5" """,
        target_entity="workstation.services.windows",
        target_attribute="status",
    ),
    "probe_eventlog_access": EpistemicProbe(
        probe_id="probe_eventlog_access",
        name="Event Log Access Probe",
        shell_command=r"""powershell -NoProfile -Command "[Console]::OutputEncoding=[Text.Encoding]::UTF8; $e=Get-WinEvent -ListLog Application -ErrorAction SilentlyContinue; [PSCustomObject]@{entity_id='workstation.eventlog'; attribute='accessible'; value=($null -ne $e); log_name=$e.LogName; record_count=$e.RecordCount; confidence=1.0} | ConvertTo-Json -Compress" """,
        target_entity="workstation.eventlog",
        target_attribute="accessible",
    ),
    "probe_disk_info": EpistemicProbe(
        probe_id="probe_disk_info",
        name="Disk Info Probe",
        shell_command=r"""powershell -NoProfile -Command "[Console]::OutputEncoding=[Text.Encoding]::UTF8; $d=Get-CimInstance Win32_LogicalDisk|Select-Object DeviceID,VolumeName,FileSystem,Size,FreeSpace; [PSCustomObject]@{entity_id='workstation.storage.disk'; attribute='info'; value=($d|ForEach-Object{@{device_id=$_.DeviceID; volume=$_.VolumeName; filesystem=$_.FileSystem; size=$_.Size; free=$_.FreeSpace}}); confidence=1.0} | ConvertTo-Json -Compress -Depth 5" """,
        target_entity="workstation.storage.disk",
        target_attribute="info",
    ),
    "probe_memory_info": EpistemicProbe(
        probe_id="probe_memory_info",
        name="Memory Info Probe",
        shell_command=r"""powershell -NoProfile -Command "[Console]::OutputEncoding=[Text.Encoding]::UTF8; $os=Get-CimInstance Win32_OperatingSystem; [PSCustomObject]@{entity_id='workstation.memory'; attribute='info'; value=@{total_visible=$os.TotalVisibleMemorySize; free_physical=$os.FreePhysicalMemory; total_virtual=$os.TotalVirtualMemorySize; free_virtual=$os.FreeVirtualMemory}; confidence=1.0} | ConvertTo-Json -Compress -Depth 5" """,
        target_entity="workstation.memory",
        target_attribute="info",
    ),
}
