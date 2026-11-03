param(
    [Parameter(Mandatory = $true)]
    [ValidateSet('StartLan', 'StartLocalhost', 'Stop', 'Check')]
    [string]$Mode
)

$ErrorActionPreference = 'Stop'
$ProjectRoot = $PSScriptRoot
$StateDirectory = Join-Path $ProjectRoot '.lan-state'
$BackendMarker = Join-Path $StateDirectory 'backend.json'
$FrontendMarker = Join-Path $StateDirectory 'frontend.json'
$BackendPort = 8000
$FrontendPort = 5173

function Get-PreferredLanAddress {
    $routes = Get-NetRoute -AddressFamily IPv4 -DestinationPrefix '0.0.0.0/0' -PolicyStore ActiveStore |
        Sort-Object RouteMetric, InterfaceIndex

    foreach ($route in $routes) {
        $address = Get-NetIPAddress -AddressFamily IPv4 -InterfaceIndex $route.InterfaceIndex -AddressState Preferred |
            Where-Object { $_.IPAddress -notlike '127.*' -and $_.IPAddress -notlike '169.254.*' } |
            Sort-Object SkipAsSource |
            Select-Object -First 1
        if ($address) {
            return $address
        }
    }

    throw 'Tidak menemukan alamat IPv4 aktif dengan default gateway. Periksa koneksi Wi-Fi/LAN.'
}

function Get-LanAddress {
    if ($env:LAN_IP) {
        $address = Get-NetIPAddress -AddressFamily IPv4 -IPAddress $env:LAN_IP -AddressState Preferred -ErrorAction SilentlyContinue
        if (-not $address) {
            throw "LAN_IP '$($env:LAN_IP)' bukan alamat IPv4 aktif pada komputer ini."
        }
        return $address
    }

    Get-PreferredLanAddress
}

function Get-ListeningPorts {
    param([int[]]$Ports)
    Get-NetTCPConnection -State Listen -ErrorAction SilentlyContinue |
        Where-Object { $_.LocalPort -in $Ports }
}

function Get-TrackedProcess {
    param([string]$MarkerPath)

    if (-not (Test-Path $MarkerPath)) {
        return $null
    }

    $record = Get-Content -Raw -Path $MarkerPath | ConvertFrom-Json
    $process = Get-CimInstance Win32_Process -Filter "ProcessId = $($record.Pid)" -ErrorAction SilentlyContinue
    if (-not $process) {
        return $null
    }

    $actualPath = [string]$process.ExecutablePath
    $expectedPath = [string]$record.ExecutablePath
    $commandLine = [string]$process.CommandLine
    $isExpectedProcess = $actualPath -and
        $actualPath.Equals($expectedPath, [StringComparison]::OrdinalIgnoreCase) -and
        $commandLine.IndexOf([string]$record.CommandMarker, [StringComparison]::OrdinalIgnoreCase) -ge 0

    if (-not $isExpectedProcess) {
        throw "PID $($record.Pid) tidak cocok dengan server project yang tercatat; proses tidak dihentikan. Periksa $MarkerPath."
    }

    return [PSCustomObject]@{
        Record = $record
        Process = $process
    }
}

function Stop-TrackedProcess {
    param([string]$MarkerPath)

    if (-not (Test-Path $MarkerPath)) {
        return
    }

    $tracked = Get-TrackedProcess -MarkerPath $MarkerPath
    if (-not $tracked) {
        Remove-Item -LiteralPath $MarkerPath
        Write-Output "Marker usang dihapus: $MarkerPath"
        return
    }

    $allProcesses = @(Get-CimInstance Win32_Process)
    $descendants = [System.Collections.Generic.List[int]]::new()
    function Add-ChildProcessIds {
        param([int]$ParentId, $ProcessList, $Result)
        foreach ($child in $ProcessList | Where-Object { $_.ParentProcessId -eq $ParentId }) {
            Add-ChildProcessIds -ParentId ([int]$child.ProcessId) -ProcessList $ProcessList -Result $Result
            $Result.Add([int]$child.ProcessId)
        }
    }
    Add-ChildProcessIds -ParentId ([int]$tracked.Record.Pid) -ProcessList $allProcesses -Result $descendants

    foreach ($processId in $descendants) {
        Stop-Process -Id $processId -Force -ErrorAction Stop
    }
    Stop-Process -Id ([int]$tracked.Record.Pid) -Force -ErrorAction Stop
    Remove-Item -LiteralPath $MarkerPath
    Write-Output "Server dihentikan: $($tracked.Record.Kind), PID $($tracked.Record.Pid)"
}

function Test-ServerReady {
    param(
        [string]$Url,
        [int]$ProcessId,
        [int]$TimeoutSeconds
    )

    $deadline = (Get-Date).AddSeconds($TimeoutSeconds)
    $lastError = 'Belum menerima respons HTTP.'
    while ((Get-Date) -lt $deadline) {
        if (-not (Get-Process -Id $ProcessId -ErrorAction SilentlyContinue)) {
            throw "Proses server (PID $ProcessId) berhenti sebelum siap."
        }
        try {
            $response = Invoke-WebRequest -UseBasicParsing -Uri $Url -TimeoutSec 2
            if ($response.StatusCode -ge 200 -and $response.StatusCode -lt 400) {
                return
            }
            $lastError = "HTTP $($response.StatusCode)"
        }
        catch {
            $lastError = $_.Exception.Message
        }
        Start-Sleep -Seconds 1
    }

    throw "Server tidak siap di $Url dalam $TimeoutSeconds detik. Respons terakhir: $lastError"
}

function Start-ProjectServers {
    param([bool]$UseLan)

    $node = (Get-Command node.exe -ErrorAction Stop).Source
    $python = Join-Path $ProjectRoot 'backend\.venv\Scripts\python.exe'
    $vite = Join-Path $ProjectRoot 'node_modules\vite\bin\vite.js'
    if (-not (Test-Path $python)) {
        throw 'Python backend belum siap. Jalankan setup_windows.bat terlebih dahulu.'
    }
    if (-not (Test-Path $vite)) {
        throw 'Vite belum terpasang. Jalankan setup_windows.bat terlebih dahulu.'
    }

    foreach ($marker in @($BackendMarker, $FrontendMarker)) {
        if (Test-Path $marker) {
            $tracked = Get-TrackedProcess -MarkerPath $marker
            if ($tracked) {
                throw "Server project sudah berjalan (PID $($tracked.Record.Pid)). Jalankan stop_lan.bat sebelum memulai ulang."
            }
            Remove-Item -LiteralPath $marker
        }
    }

    $ip = Get-LanAddress
    if ($UseLan) {
        $profile = Get-NetConnectionProfile -InterfaceIndex $ip.InterfaceIndex -ErrorAction SilentlyContinue
        if (-not $profile -or $profile.NetworkCategory -ne 'Private') {
            $category = if ($profile) { $profile.NetworkCategory } else { 'tidak diketahui' }
            throw "Profil jaringan pada interface $($ip.InterfaceAlias) adalah '$category'. start_lan.bat hanya berjalan pada profil Private; jangan ubah profil kecuali jaringan ini tepercaya."
        }
        $hostAddress = '0.0.0.0'
        $apiUrl = "http://$($ip.IPAddress):$BackendPort"
        $origins = "http://localhost:$FrontendPort,http://127.0.0.1:$FrontendPort,http://$($ip.IPAddress):$FrontendPort"
        $frontendUrl = "http://$($ip.IPAddress):$FrontendPort"
        $backendUrl = "http://$($ip.IPAddress):$BackendPort"
        $modeName = 'LAN'
    }
    else {
        $hostAddress = '127.0.0.1'
        $apiUrl = "http://127.0.0.1:$BackendPort"
        $origins = "http://localhost:$FrontendPort,http://127.0.0.1:$FrontendPort"
        $frontendUrl = "http://127.0.0.1:$FrontendPort"
        $backendUrl = "http://127.0.0.1:$BackendPort"
        $modeName = 'localhost'
    }

    $occupied = Get-ListeningPorts -Ports @($FrontendPort, $BackendPort)
    if ($occupied) {
        $details = ($occupied | ForEach-Object { "$($_.LocalAddress):$($_.LocalPort) (PID $($_.OwningProcess))" }) -join ', '
        throw "Port yang dibutuhkan sudah dipakai: $details. Hentikan server project yang lama atau periksa proses pemilik port."
    }

    New-Item -ItemType Directory -Path $StateDirectory -Force | Out-Null
    $oldApiUrl = $env:VITE_API_URL
    $oldOrigins = $env:FRONTEND_ORIGINS
    $backendProcess = $null
    $frontendProcess = $null
    try {
        $env:FRONTEND_ORIGINS = $origins
        $backendArguments = "-m uvicorn app.main:app --host $hostAddress --port $BackendPort"
        if (-not $UseLan) {
            $backendArguments += ' --reload'
        }
        $backendProcess = Start-Process -FilePath $python -ArgumentList $backendArguments -WorkingDirectory (Join-Path $ProjectRoot 'backend') -PassThru -WindowStyle Normal
        @{
            Kind = 'FastAPI'
            Pid = $backendProcess.Id
            ExecutablePath = $python
            CommandMarker = "uvicorn app.main:app --host $hostAddress --port $BackendPort"
        } | ConvertTo-Json | Set-Content -Path $BackendMarker -Encoding UTF8

        $env:VITE_API_URL = $apiUrl
        $frontendArguments = "`"$vite`" --host $hostAddress --port $FrontendPort --strictPort"
        $frontendProcess = Start-Process -FilePath $node -ArgumentList $frontendArguments -WorkingDirectory $ProjectRoot -PassThru -WindowStyle Normal
        @{
            Kind = 'Vite'
            Pid = $frontendProcess.Id
            ExecutablePath = $node
            CommandMarker = Join-Path $ProjectRoot 'node_modules\vite\bin\vite.js'
        } | ConvertTo-Json | Set-Content -Path $FrontendMarker -Encoding UTF8

        Test-ServerReady -Url "$backendUrl/api/health" -ProcessId $backendProcess.Id -TimeoutSeconds 30
        Test-ServerReady -Url $frontendUrl -ProcessId $frontendProcess.Id -TimeoutSeconds 15
    }
    catch {
        $startError = $_
        foreach ($marker in @($FrontendMarker, $BackendMarker)) {
            try {
                Stop-TrackedProcess -MarkerPath $marker
            }
            catch {
                Write-Warning "Pembersihan server gagal: $($_.Exception.Message)"
            }
        }
        throw $startError
    }
    finally {
        $env:VITE_API_URL = $oldApiUrl
        $env:FRONTEND_ORIGINS = $oldOrigins
    }

    Write-Output "${modeName}: kedua server siap."
    Write-Output "Website: $frontendUrl"
    Write-Output "Admin:   $frontendUrl/admin"
    Write-Output "API:     $backendUrl"
    Write-Output "Swagger: $backendUrl/docs"
    Write-Output "Health:  $backendUrl/api/health"
    if ($UseLan) {
        Write-Output "IPv4:    $($ip.IPAddress) ($($ip.InterfaceAlias))"
        Write-Output 'Firewall tidak diubah. Jika koneksi masuk diblokir, gunakan panduan LAN_SETUP_GUIDE.md.'
    }
    Write-Output 'Log tersedia pada jendela terminal masing-masing server.'
}

try {
    switch ($Mode) {
        'StartLan' {
            Start-ProjectServers -UseLan $true
        }
        'StartLocalhost' {
            Start-ProjectServers -UseLan $false
        }
        'Stop' {
            Stop-TrackedProcess -MarkerPath $FrontendMarker
            Stop-TrackedProcess -MarkerPath $BackendMarker
            Write-Output 'Proses lain di luar PID server project yang tercatat tidak disentuh.'
        }
        'Check' {
            $ip = Get-LanAddress
            $profile = Get-NetConnectionProfile -InterfaceIndex $ip.InterfaceIndex -ErrorAction SilentlyContinue
            Write-Output "Interface aktif: $($ip.InterfaceAlias)"
            Write-Output "IPv4: $($ip.IPAddress)"
            Write-Output "Network profile: $(if ($profile) { $profile.NetworkCategory } else { 'tidak diketahui' })"
            foreach ($port in @($FrontendPort, $BackendPort)) {
                $listeners = @(Get-ListeningPorts -Ports @($port))
                if ($listeners.Count) {
                    $owners = ($listeners | ForEach-Object { "$($_.LocalAddress) PID $($_.OwningProcess)" }) -join ', '
                    Write-Output "Port $port LISTENING: $owners"
                }
                else {
                    Write-Output "Port $port tidak listening."
                }
            }
            Write-Output "Frontend localhost: http://127.0.0.1:$FrontendPort"
            Write-Output "Frontend LAN:       http://$($ip.IPAddress):$FrontendPort"
            Write-Output "Backend LAN:        http://$($ip.IPAddress):$BackendPort"
            Write-Output "Swagger LAN:        http://$($ip.IPAddress):$BackendPort/docs"
            $firewall = Get-NetFirewallProfile | Select-Object Name, Enabled
            Write-Output 'Status Windows Defender Firewall:'
            $firewall | Format-Table -AutoSize | Out-String | Write-Output
            if ($profile -and $profile.NetworkCategory -ne 'Private') {
                Write-Warning 'Profil aktif bukan Private; start_lan.bat tidak akan menjalankan server LAN.'
            }
        }
    }
}
catch {
    Write-Error $_.Exception.Message
    exit 1
}
