from core.models import EpistemicProbe

SOFTWARE_UI_PROBES = {
    "probe_installed_software": EpistemicProbe(
        probe_id="probe_installed_software",
        name="Installed Software Inventory Probe",
        shell_command=r"""powershell -NoProfile -Command "[Console]::OutputEncoding=[Text.Encoding]::UTF8; $sw = @(Get-ItemProperty 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\*', 'HKLM:\SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall\*' -ErrorAction SilentlyContinue | Where-Object {$_.DisplayName} | Select-Object DisplayName, DisplayVersion, Publisher, InstallDate | Sort-Object DisplayName); [PSCustomObject]@{entity_id='workstation.software'; attribute='inventoried'; value=($sw.Count -gt 0); count=$sw.Count; sample=@($sw | Select-Object -First 25 | ForEach-Object { @{name=$_.DisplayName; version=$_.DisplayVersion; publisher=$_.Publisher; date=$_.InstallDate} }); confidence=1.0} | ConvertTo-Json -Compress -Depth 5" """,
        target_entity="workstation.software",
        target_attribute="inventoried",
    ),
    "probe_startup_programs": EpistemicProbe(
        probe_id="probe_startup_programs",
        name="Startup Programs (Run/RunOnce) Probe",
        shell_command=r"""powershell -NoProfile -Command "[Console]::OutputEncoding=[Text.Encoding]::UTF8; $run = Get-ItemProperty 'HKCU:\SOFTWARE\Microsoft\Windows\CurrentVersion\Run', 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Run' -ErrorAction SilentlyContinue; $ro = Get-ItemProperty 'HKCU:\SOFTWARE\Microsoft\Windows\CurrentVersion\RunOnce', 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\RunOnce' -ErrorAction SilentlyContinue; [PSCustomObject]@{entity_id='workstation.startup'; attribute='programs'; value=@{run=@($run.PSObject.Properties | Where-Object {$_.Name -notlike 'PS*'} | ForEach-Object { @{name=$_.Name; value=$_.Value} }); runonce=@($ro.PSObject.Properties | Where-Object {$_.Name -notlike 'PS*'} | ForEach-Object { @{name=$_.Name; value=$_.Value} })}; confidence=1.0} | ConvertTo-Json -Compress -Depth 5" """,
        target_entity="workstation.startup",
        target_attribute="programs",
    ),
    "probe_file_associations": EpistemicProbe(
        probe_id="probe_file_associations",
        name="File Associations Probe",
        shell_command=r"""powershell -NoProfile -Command "[Console]::OutputEncoding=[Text.Encoding]::UTF8; $assoc = cmd /c assoc 2>&1; $ftype = cmd /c ftype 2>&1; [PSCustomObject]@{entity_id='workstation.fileassoc'; attribute='mappings'; value=@{assoc=($assoc -join ([string][char]10)); ftype=($ftype -join ([string][char]10))}; confidence=1.0} | ConvertTo-Json -Compress" """,
        target_entity="workstation.fileassoc",
        target_attribute="mappings",
    ),
    "probe_environment_variables": EpistemicProbe(
        probe_id="probe_environment_variables",
        name="Environment Variables Probe",
        shell_command=r"""powershell -NoProfile -Command "[Console]::OutputEncoding=[Text.Encoding]::UTF8; $mask = { param($k,$v) if ($k -match 'KEY|TOKEN|SECRET|PASS|AUTH|CRED') { '[REDACTED_ENV]' } else { $v } }; $sys = [Environment]::GetEnvironmentVariables('Machine'); $usr = [Environment]::GetEnvironmentVariables('User'); $proc = Get-ChildItem Env:; [PSCustomObject]@{entity_id='workstation.env'; attribute='variables'; value=@{system=@($sys.Keys | ForEach-Object { @{name=$_; value=(& $mask $_ $sys[$_])} }); user=@($usr.Keys | ForEach-Object { @{name=$_; value=(& $mask $_ $usr[$_])} }); process=@($proc | ForEach-Object { @{name=$_.Name; value=(& $mask $_.Name $_.Value)} })}; confidence=1.0} | ConvertTo-Json -Compress -Depth 5" """,
        target_entity="workstation.env",
        target_attribute="variables",
    ),
    "probe_powershell_modules": EpistemicProbe(
        probe_id="probe_powershell_modules",
        name="PowerShell Modules Probe",
        shell_command=r"""powershell -NoProfile -Command "[Console]::OutputEncoding=[Text.Encoding]::UTF8; $mod = @(Get-Module -ListAvailable | Select-Object Name, Version, Repository); [PSCustomObject]@{entity_id='workstation.psmodules'; attribute='core'; value=($mod.Count -gt 0); count=$mod.Count; modules=@($mod | Select-Object -First 30 | ForEach-Object { @{name=$_.Name; version=$_.Version.ToString()} }); confidence=1.0} | ConvertTo-Json -Compress -Depth 5" """,
        target_entity="workstation.psmodules",
        target_attribute="core",
    ),
    "probe_python_packages": EpistemicProbe(
        probe_id="probe_python_packages",
        name="Python Packages Probe",
        shell_command=r"""powershell -NoProfile -Command "[Console]::OutputEncoding=[Text.Encoding]::UTF8; $py = @(python -m pip list --format=json 2>$null | ConvertFrom-Json); [PSCustomObject]@{entity_id='workstation.python.packages'; attribute='ready'; value=(($LASTEXITCODE -eq 0) -and ($py.Count -ge 0)); count=$py.Count; packages=@($py | ForEach-Object { @{name=$_.name; version=$_.version} }); confidence=1.0} | ConvertTo-Json -Compress -Depth 5" """,
        target_entity="workstation.python.packages",
        target_attribute="ready",
    ),
    "probe_dotnet_runtimes": EpistemicProbe(
        probe_id="probe_dotnet_runtimes",
        name=".NET Runtimes/SDKs Probe",
        shell_command=r"""powershell -NoProfile -Command "[Console]::OutputEncoding=[Text.Encoding]::UTF8; $rt = dotnet --list-runtimes 2>&1; $sdk = dotnet --list-sdks 2>&1; [PSCustomObject]@{entity_id='workstation.dotnet'; attribute='runtimes'; value=@{runtimes=($rt -join ([string][char]10)); sdks=($sdk -join ([string][char]10))}; confidence=1.0} | ConvertTo-Json -Compress" """,
        target_entity="workstation.dotnet",
        target_attribute="runtimes",
    ),
    "probe_running_processes": EpistemicProbe(
        probe_id="probe_running_processes",
        name="Running Processes Detailed Probe",
        shell_command=r"""powershell -NoProfile -Command "[Console]::OutputEncoding=[Text.Encoding]::UTF8; $p = Get-Process | Select-Object Id, ProcessName, CPU, WS, VM, Handles, Path, Company, Description | Sort-Object WS -Descending; [PSCustomObject]@{entity_id='workstation.processes'; attribute='running'; value=@($p | Select-Object -First 50 | ForEach-Object { @{pid=$_.Id; name=$_.ProcessName; cpu=$_.CPU; ws_mb=[math]::Round($_.WS/1MB,2); vm_mb=[math]::Round($_.VM/1MB,2); handles=$_.Handles; path=$_.Path} }); confidence=1.0} | ConvertTo-Json -Compress -Depth 5" """,
        target_entity="workstation.processes",
        target_attribute="running",
    ),
}
