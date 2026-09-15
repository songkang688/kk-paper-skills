# md -> PDF wrapper retained from kkstoryline (Windows convenience).
#
#   .\md2pdf.ps1 <report.md> [-Output reports/new.pdf] [-Serif] [-KeepHtml]
#   .\md2pdf.ps1 -Check
#
# Locates an existing Python interpreter, without installing anything, then
# calls md2pdf.py. All capability checks and safety guards live in the .py,
# so `python md2pdf.py <target>` works identically without this wrapper.

param(
  [Parameter(Position = 0)][string]$Target,
  [string]$Output,
  [switch]$Serif,
  [switch]$KeepHtml,
  [switch]$Check
)

$ErrorActionPreference = 'Stop'

if (-not $Target -and -not $Check) { throw "usage: .\md2pdf.ps1 <report.md> [-Output reports/new.pdf] [-Serif] [-KeepHtml] | -Check" }

# Interpreter discovery: PATH first, then the py launcher, then the standard
# per-user and machine-wide install roots. No pinned version numbers.
$py = $null
foreach ($n in @('python3', 'python')) {
  $c = Get-Command $n -ErrorAction SilentlyContinue
  # Windows ships an App Execution Alias stub that resolves but cannot run.
  if ($c -and $c.Source -and $c.Source -notlike '*WindowsApps*') { $py = $c.Source; break }
}
if (-not $py) {
  $launcher = Get-Command py -ErrorAction SilentlyContinue
  if ($launcher) {
    $p = (& $launcher.Source -3 -c "import sys; print(sys.executable)" 2>$null)
    if ($LASTEXITCODE -eq 0 -and $p) { $py = $p.Trim() }
  }
}
if (-not $py) {
  $roots = @("$env:LOCALAPPDATA\Programs\Python", "$env:ProgramFiles\Python*", "C:\") |
           Where-Object { $_ }
  foreach ($r in $roots) {
    $hit = Get-ChildItem -Path $r -Filter 'python.exe' -Recurse -Depth 2 -ErrorAction SilentlyContinue |
           Sort-Object FullName -Descending | Select-Object -First 1
    if ($hit) { $py = $hit.FullName; break }
  }
}
if (-not $py) { throw "python not found. Install Python 3 from python.org, or add it to PATH." }

$script = Join-Path $PSScriptRoot 'md2pdf.py'
if (-not (Test-Path $script)) { throw "md2pdf.py not found next to this wrapper" }

$argv = @($script)
if ($Check) { $argv += '--check' } else { $argv += $Target }
if ($Serif)    { $argv += '--serif' }
if ($KeepHtml) { $argv += '--keep-html' }
if ($Output)   { $argv += '--output'; $argv += $Output }

& $py @argv
exit $LASTEXITCODE
