param(
    [ValidateSet('major', 'minor', 'patch')]
    [string]$Bump = 'patch'
)

$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$output = Join-Path $root 'deployment'

Push-Location $root
try {
    Write-Host 'Building production frontend...'
    & npm.cmd run build
    if ($LASTEXITCODE -ne 0) { throw "Frontend build failed (exit $LASTEXITCODE)." }

    if (-not (Test-Path (Join-Path $output '.git'))) {
        if (Test-Path $output) {
            $contents = @(Get-ChildItem -Force $output)
            if ($contents.Count -gt 0) { throw 'deployment/ already exists and is not a deployment Git repository.' }
        } else {
            New-Item -ItemType Directory -Path $output | Out-Null
        }
        git -C $output init --initial-branch=main
        if ($LASTEXITCODE -ne 0) { throw 'Could not initialize deployment Git repository.' }
    }
    if (Test-Path (Join-Path $output '.env')) { throw 'deployment/.env exists. Move it outside the deployment repository before building to keep secrets safe.' }
    git -C $output diff --quiet
    if ($LASTEXITCODE -ne 0) { throw 'deployment/ has uncommitted tracked changes; commit or revert them before building the next version.' }

    $versionFile = Join-Path $output 'VERSION'
    if (Test-Path $versionFile) {
        $version = (Get-Content $versionFile -Raw).Trim()
        if ($version -notmatch '^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)$') { throw "Invalid SemVer in deployment/VERSION: $version" }
        $parts = @([int]$Matches[1], [int]$Matches[2], [int]$Matches[3])
        switch ($Bump) {
            'major' { $parts[0]++; $parts[1] = 0; $parts[2] = 0 }
            'minor' { $parts[1]++; $parts[2] = 0 }
            'patch' { $parts[2]++ }
        }
        $nextVersion = '{0}.{1}.{2}' -f $parts[0], $parts[1], $parts[2]
    } else {
        $nextVersion = '1.0.0'
    }

    foreach ($path in @('frontend', 'backend', 'Caddyfile', 'compose.yaml', '.dockerignore', '.env.example', 'README.md', 'VERSION', 'CHANGELOG.md')) {
        $target = Join-Path $output $path
        if (Test-Path $target -PathType Container) { Remove-Item -LiteralPath $target -Recurse -Force }
        elseif (Test-Path $target) { Remove-Item -LiteralPath $target -Force }
    }

    New-Item -ItemType Directory -Path (Join-Path $output 'frontend') -Force | Out-Null
    New-Item -ItemType Directory -Path (Join-Path $output 'backend\app') -Force | Out-Null
    Copy-Item (Join-Path $root 'dist\*') (Join-Path $output 'frontend') -Recurse -Force
    Get-ChildItem (Join-Path $root 'backend\app') -Filter '*.py' -File -Recurse | ForEach-Object {
        $relativePath = $_.FullName.Substring((Join-Path $root 'backend\app').Length).TrimStart('\')
        $destination = Join-Path (Join-Path $output 'backend\app') $relativePath
        New-Item -ItemType Directory -Path (Split-Path -Parent $destination) -Force | Out-Null
        Copy-Item -LiteralPath $_.FullName -Destination $destination -Force
    }
    Copy-Item (Join-Path $root 'backend\requirements.txt') (Join-Path $output 'backend\requirements.txt')
    Copy-Item (Join-Path $root 'deploy\Caddyfile') $output
    Copy-Item (Join-Path $root 'deploy\compose.yaml') $output
    Copy-Item (Join-Path $root 'deploy\README.md') (Join-Path $output 'README.md')
    Copy-Item (Join-Path $root 'deploy\env.example') (Join-Path $output '.env.example')
    Copy-Item (Join-Path $root 'deploy\frontend.Dockerfile') (Join-Path $output 'frontend\Dockerfile')
    Copy-Item (Join-Path $root 'deploy\nginx.conf') (Join-Path $output 'frontend\nginx.conf')
    Copy-Item (Join-Path $root 'deploy\backend.Dockerfile') (Join-Path $output 'backend\Dockerfile')
    Copy-Item (Join-Path $root 'deploy\dockerignore') (Join-Path $output 'backend\.dockerignore')
    Set-Content -Path (Join-Path $output 'frontend\.dockerignore') -Value "Dockerfile`n.dockerignore`n"
    Set-Content -Path (Join-Path $output '.gitignore') -Value ".env`n*.log`n__pycache__/`n*.py[cod]`n"
    Set-Content -Path $versionFile -Value $nextVersion -NoNewline

    $changeLog = Join-Path $output 'CHANGELOG.md'
    $date = Get-Date -Format 'yyyy-MM-dd'
    $sourceRevision = (git -C $root rev-parse --short HEAD).Trim()
    git -C $root status --porcelain --untracked-files=normal | Out-Null
    if ($LASTEXITCODE -ne 0) { throw 'Could not inspect source repository status.' }
    $sourceDirty = [bool](git -C $root status --porcelain --untracked-files=normal)
    $sourceStamp = if ($sourceDirty) { "$sourceRevision (working tree changes)" } else { $sourceRevision }
    $entry = "## v$nextVersion ($date)`n`n- Built from source revision $sourceStamp.`n"
    if (Test-Path $changeLog) { $entry + "`n" + (Get-Content $changeLog -Raw) | Set-Content $changeLog }
    else { Set-Content -Path $changeLog -Value "# Deployment changelog`n`n$entry" }

    git -C $output config user.name 'Deployment Builder'
    git -C $output config user.email 'deployment@localhost'
    git -C $output add --all
    if ($LASTEXITCODE -ne 0) { throw 'Could not stage deployment files.' }
    git -C $output commit -m "chore(release): v$nextVersion"
    if ($LASTEXITCODE -ne 0) { throw "Could not create deployment release v$nextVersion. Check whether there are changes and Git is available." }
    git -C $output tag -a "v$nextVersion" -m "Deployment v$nextVersion"
    if ($LASTEXITCODE -ne 0) { throw "Could not create release tag v$nextVersion." }

    Write-Host "Deployment v$nextVersion created in deployment/ (commit + tag v$nextVersion)."
    Write-Host 'Push deployment/ to a separate Git remote, then deploy that repository on the Linux server.'
} finally {
    Pop-Location
}
