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

function Test-PortAvailable {
    param([int]$Port)
    $listener = [System.Net.Sockets.TcpListener]::new([System.Net.IPAddress]::Any, $Port)
    $available = $false
    try {
        $listener.ExclusiveAddressUse = $true
        $listener.Start()
        $available = $true
    }
    catch {
        $available = $false
    }
    finally {
        $listener.Stop()
    }
    return $available
}

function Get-AvailablePort {
    param([int]$PreferredPort, [int]$SearchLimit = 100)
    for ($candidate = $PreferredPort; $candidate -lt ($PreferredPort + $SearchLimit); $candidate++) {
        if (Test-PortAvailable -Port $candidate) {
            return $candidate
        }
    }
    throw "Tidak menemukan port kosong mulai dari $PreferredPort setelah memeriksa $SearchLimit port."
}

function Get-PortOwnerId {
    param([int]$Port)
    $matches = netstat.exe -ano -p tcp 2>$null | Select-String -Pattern "^\s*TCP\s+\S+:$Port\s+\S+\s+LISTENING\s+(\d+)\s*$"
    foreach ($match in $matches) {
        if ($match.Matches[0].Groups[1].Value -match '^\d+$') {
            return [int]$match.Matches[0].Groups[1].Value
        }
    }
    return $null
}

function Get-ConfiguredPort {
    param([string]$MarkerPath, [string]$Property, [int]$DefaultPort)
    if (Test-Path $MarkerPath) {
        try {
            $record = Get-Content -Raw -Path $MarkerPath | ConvertFrom-Json
            if ($record.$Property -as [int]) { return [int]$record.$Property }
        } catch { }
    }
    return $DefaultPort
}

function Get-PortStatus {
    param([int]$Port)
    if (Test-PortAvailable -Port $Port) {
        return "Port $Port tersedia."
    }
    $owner = Get-PortOwnerId -Port $Port
    if ($owner) {
        return "Port $Port dipakai PID $owner."
    }
    return "Port $Port dipakai proses lain (PID tidak dapat dibaca)."
}

function Get-TrackedProcess {
    param([string]$MarkerPath)

    if (-not (Test-Path $MarkerPath)) {
        return $null
    }

    $record = Get-Content -Raw -Path $MarkerPath | ConvertFrom-Json
    if (-not $record.StartTimeUtc) {
        throw "Marker lama tidak memiliki waktu mulai yang aman untuk memverifikasi PID. Pastikan servernya berhenti, lalu hapus $MarkerPath dan jalankan ulang launcher."
    }
    $process = Get-Process -Id ([int]$record.Pid) -ErrorAction SilentlyContinue
    if (-not $process) {
        return $null
    }

    $actualPath = [string]$process.Path
    $expectedPath = [string]$record.ExecutablePath
    $isExpectedProcess = $actualPath -and
        $actualPath.Equals($expectedPath, [StringComparison]::OrdinalIgnoreCase)
    if ($isExpectedProcess -and $record.StartTimeUtc) {
        $actualStartTime = $process.StartTime.ToUniversalTime().ToString('o')
        $isExpectedProcess = $actualStartTime -eq [string]$record.StartTimeUtc
    }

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
                if (-not (Get-Process -Id $ProcessId -ErrorAction SilentlyContinue)) {
                    throw "Proses server (PID $ProcessId) berhenti saat pemeriksaan health."
                }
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

    $backendPort = Get-AvailablePort -PreferredPort $BackendPort
    $frontendPort = Get-AvailablePort -PreferredPort $FrontendPort
    if ($backendPort -ne $BackendPort) { Write-Output "Port $BackendPort sedang dipakai; backend akan memakai $backendPort. $(Get-PortStatus -Port $BackendPort)" }
    if ($frontendPort -ne $FrontendPort) { Write-Output "Port $FrontendPort sedang dipakai; frontend akan memakai $frontendPort. $(Get-PortStatus -Port $FrontendPort)" }

    if ($UseLan) {
        $ip = Get-LanAddress
        $profile = Get-NetConnectionProfile -InterfaceIndex $ip.InterfaceIndex -ErrorAction SilentlyContinue
        if (-not $profile -or $profile.NetworkCategory -ne 'Private') {
            $category = if ($profile) { $profile.NetworkCategory } else { 'tidak diketahui' }
            throw "Profil jaringan pada interface $($ip.InterfaceAlias) adalah '$category'. start_lan.bat hanya berjalan pada profil Private; jangan ubah profil kecuali jaringan ini tepercaya."
        }
        $hostAddress = '0.0.0.0'
        $apiUrl = "http://$($ip.IPAddress):$backendPort"
        $origins = "http://localhost:$frontendPort,http://127.0.0.1:$frontendPort,http://$($ip.IPAddress):$frontendPort"
        $frontendUrl = "http://$($ip.IPAddress):$frontendPort"
        $backendUrl = "http://$($ip.IPAddress):$backendPort"
        $modeName = 'LAN'
    }
    else {
        $hostAddress = '127.0.0.1'
        $apiUrl = "http://127.0.0.1:$backendPort"
        $origins = "http://localhost:$frontendPort,http://127.0.0.1:$frontendPort"
        $frontendUrl = "http://127.0.0.1:$frontendPort"
        $backendUrl = "http://127.0.0.1:$backendPort"
        $modeName = 'localhost'
    }

    New-Item -ItemType Directory -Path $StateDirectory -Force | Out-Null
    $oldApiUrl = $env:VITE_API_URL
    $oldOrigins = $env:FRONTEND_ORIGINS
    $backendProcess = $null
    $frontendProcess = $null
    try {
        $env:FRONTEND_ORIGINS = $origins
        $backendArguments = "-m uvicorn app.main:app --host $hostAddress --port $backendPort"
        $backendProcess = Start-Process -FilePath $python -ArgumentList $backendArguments -WorkingDirectory (Join-Path $ProjectRoot 'backend') -PassThru -WindowStyle Normal
        @{
            Kind = 'FastAPI'
            Pid = $backendProcess.Id
            Port = $backendPort
            ExecutablePath = $python
            StartTimeUtc = $backendProcess.StartTime.ToUniversalTime().ToString('o')
        } | ConvertTo-Json | Set-Content -Path $BackendMarker -Encoding UTF8

        $env:VITE_API_URL = $apiUrl
        $frontendArguments = "`"$vite`" --host $hostAddress --port $frontendPort --strictPort"
        $frontendProcess = Start-Process -FilePath $node -ArgumentList $frontendArguments -WorkingDirectory $ProjectRoot -PassThru -WindowStyle Normal
        @{
            Kind = 'Vite'
            Pid = $frontendProcess.Id
            Port = $frontendPort
            ExecutablePath = $node
            StartTimeUtc = $frontendProcess.StartTime.ToUniversalTime().ToString('o')
        } | ConvertTo-Json | Set-Content -Path $FrontendMarker -Encoding UTF8

        Test-ServerReady -Url "$backendUrl/api/health" -ProcessId $backendProcess.Id -TimeoutSeconds 30
        Test-ServerReady -Url $frontendUrl -ProcessId $frontendProcess.Id -TimeoutSeconds 15
        if (-not (Get-Process -Id $backendProcess.Id -ErrorAction SilentlyContinue)) {
            throw 'Proses backend berhenti setelah health check.'
        }
        if (-not (Get-Process -Id $frontendProcess.Id -ErrorAction SilentlyContinue)) {
            throw 'Proses frontend berhenti setelah health check.'
        }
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
            try { $ip = Get-LanAddress } catch { $ip = $null }
            $profile = if ($ip) { Get-NetConnectionProfile -InterfaceIndex $ip.InterfaceIndex -ErrorAction SilentlyContinue } else { $null }
            $checkBackendPort = Get-ConfiguredPort -MarkerPath $BackendMarker -Property 'Port' -DefaultPort $BackendPort
            $checkFrontendPort = Get-ConfiguredPort -MarkerPath $FrontendMarker -Property 'Port' -DefaultPort $FrontendPort
            if ($ip) {
                Write-Output "Interface aktif: $($ip.InterfaceAlias)"
                Write-Output "IPv4: $($ip.IPAddress)"
                Write-Output "Network profile: $(if ($profile) { $profile.NetworkCategory } else { 'tidak diketahui' })"
            } else {
                Write-Output 'Info jaringan LAN tidak dapat dibaca; status localhost tetap tersedia.'
            }
            foreach ($port in @($checkFrontendPort, $checkBackendPort)) {
                if (Test-PortAvailable -Port $port) {
                    Write-Output "Port $port tidak listening."
                } else {
                    Write-Output (Get-PortStatus -Port $port)
                }
            }
            Write-Output "Frontend localhost: http://127.0.0.1:$checkFrontendPort"
            Write-Output "Backend localhost:  http://127.0.0.1:$checkBackendPort"
            Write-Output "Swagger localhost:  http://127.0.0.1:$checkBackendPort/docs"
            if ($ip) {
                Write-Output "Frontend LAN:       http://$($ip.IPAddress):$checkFrontendPort"
                Write-Output "Backend LAN:        http://$($ip.IPAddress):$checkBackendPort"
                Write-Output "Swagger LAN:        http://$($ip.IPAddress):$checkBackendPort/docs"
            }
            try {
                $firewall = Get-NetFirewallProfile | Select-Object Name, Enabled
                Write-Output 'Status Windows Defender Firewall:'
                $firewall | Format-Table -AutoSize | Out-String | Write-Output
            } catch { Write-Output 'Status firewall tidak dapat dibaca tanpa izin tambahan.' }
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
