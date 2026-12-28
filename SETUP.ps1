$ErrorActionPreference='Stop'
if ($args.Count -and $args[0] -eq '--tools') {
    $args=@($args | Select-Object -Skip 1)
    if (!(Get-Command winget.exe -ErrorAction SilentlyContinue)) {throw 'WinGet unavailable. See SETUP.md.'}
    $packages=@()
    if (!(Get-Command py.exe -ErrorAction SilentlyContinue) -or !(& py.exe -0p 2>$null | Select-String '3\.(11|12|13|14)\b')) {
        $packages+='Python.Python.3.13'
    }
    if (!(Get-Command ffmpeg.exe -ErrorAction SilentlyContinue) -or !(Get-Command ffprobe.exe -ErrorAction SilentlyContinue)) {
        $packages+='Gyan.FFmpeg'
    }
    if ($args -contains '--motion' -and !(Get-Command npm.cmd -ErrorAction SilentlyContinue)) {$packages+='OpenJS.NodeJS.LTS'}
    foreach ($package in $packages) {
        & winget.exe install --id $package -e
        if ($LASTEXITCODE) {throw "Check WinGet output for $package"}
    }
    if ($packages.Count) {
        $env:Path=[Environment]::GetEnvironmentVariable('Path','Machine')+';'+[Environment]::GetEnvironmentVariable('Path','User')+';'+$env:Path
    }
}
$action='setup'
if ($args.Count -and $args[0] -in 'setup','studio','check') {
    $action=$args[0]
    $args=@($args | Select-Object -Skip 1)
}
$py=$null
if (Get-Command py.exe -ErrorAction SilentlyContinue) {
    foreach ($v in '3.13','3.12','3.11','3.14') {
        try { $candidate= & py.exe "-$v" -c 'import sys; print(sys.executable)' 2>$null } catch { continue }
        if ($LASTEXITCODE -eq 0 -and $candidate) { $py=$candidate;break }
    }
}
if (!$py -and (Get-Command python.exe -ErrorAction SilentlyContinue)) {
    $py= & python.exe -c 'import sys; print(sys.executable if sys.version_info >= (3,11) else "")'
}
if (!$py) { throw 'Install Python 3.13 with Tk and the py launcher. See SETUP.md.' }
& $py -B "$PSScriptRoot\kit.py" $action @args
if ($LASTEXITCODE) { exit $LASTEXITCODE }
