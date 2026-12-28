# Runs a heavy command (ffmpeg, a Remotion render) gently, so the machine stays usable while it works.
# Lesson from a real project: a full render on every logical processor froze a workstation hard, twice.
# This runner gives the job only some of the logical processors and the Idle priority, so anything the user does
# comes first. Child processes (Remotion's browser workers, ffmpeg) inherit both. Run one heavy job at a time.
#
# Usage (the argument line is passed as one string, exactly as the program should receive it):
#   powershell -NoProfile -ExecutionPolicy Bypass -File run_light.ps1 -Exe <program> -ArgLine '<arguments>'
#       [-Cores 16-27] [-Priority Idle] [-WorkDir <folder>]
#   or set the environment variable RUN_LIGHT_ARGS and leave out -ArgLine (handy from bash, where quoting is hard).
#
# -Cores   logical processors to use, as ranges: "16-27" or "0-3,8". Default: the upper half of them. On Intel
#          hybrid CPUs the efficiency cores are usually the highest numbers: check yours in Task Manager or with
#          Get-CimInstance Win32_Processor.
# -Priority Idle (default), BelowNormal or Normal.
param([Parameter(Mandatory = $true)][string]$Exe,
      [string]$ArgLine = $env:RUN_LIGHT_ARGS,
      [string]$WorkDir = (Get-Location).Path,
      [string]$Cores = "",
      [ValidateSet("Idle", "BelowNormal", "Normal")][string]$Priority = "Idle")

$n = [Environment]::ProcessorCount
if (-not $Cores) { $Cores = "$([math]::Floor($n / 2))-$($n - 1)" }
[long]$mask = 0
foreach ($part in $Cores.Split(",")) {
    $ends = $part.Trim().Split("-")
    $lo = [int]$ends[0]; $hi = [int]$ends[-1]
    if ($lo -lt 0 -or $hi -ge [math]::Min($n, 63) -or $lo -gt $hi) { throw "-Cores '$part' is outside 0-$([math]::Min($n, 63) - 1)" }
    for ($i = $lo; $i -le $hi; $i++) { $mask = $mask -bor ([long]1 -shl $i) }
}

$psi = New-Object System.Diagnostics.ProcessStartInfo
$psi.FileName = $Exe
$psi.Arguments = $ArgLine
$psi.WorkingDirectory = $WorkDir
$psi.UseShellExecute = $false
$p = [System.Diagnostics.Process]::Start($psi)
try { $p.ProcessorAffinity = [IntPtr]$mask; $p.PriorityClass = $Priority }
catch { Write-Warning "could not limit the process: $_" }
Write-Host "run_light: pid $($p.Id) on logical processors $Cores of $n, priority $Priority"
$p.WaitForExit()
exit $p.ExitCode
