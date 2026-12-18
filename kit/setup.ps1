# Windows: finds or installs Python, then hands over to kit/setup/main.py. Takes the same options as setup.sh: see README.md.
$ErrorActionPreference = 'Stop'

function Find-Python {
  # python.exe can be a Store placeholder that prints nothing, so only a version it actually prints counts
  foreach ($c in @(@('py', '-3'), @('python'))) {
    if (-not (Get-Command $c[0] -ErrorAction SilentlyContinue)) { continue }
    $extra = @($c | Select-Object -Skip 1)
    try { $v = & $c[0] @extra -c "import sys; print(sys.version_info >= (3, 10)); print(sys.executable)" } catch { continue }
    if ($v -and $v[0] -eq 'True') { return $v[1] }
  }
  # just installed by winget: not on this terminal's PATH yet
  $fresh = Get-ChildItem "$env:LOCALAPPDATA\Programs\Python\Python3*\python.exe" -ErrorAction SilentlyContinue | Select-Object -Last 1
  if ($fresh) { return $fresh.FullName }
}

$root = Split-Path $PSScriptRoot -Parent
$venvPython = Join-Path $root '.venv\Scripts\python.exe'
if (-not (Test-Path $venvPython)) {
  $python = Find-Python
  if (-not $python) {
    Write-Host 'Python 3.10 or newer is needed and was not found.'
    if ($args -notcontains '--yes' -and (Read-Host 'Install it now with winget? y or n') -notmatch '^y') { exit 1 }
    winget install --id Python.Python.3.13 -e --scope user --accept-package-agreements --accept-source-agreements
    $python = Find-Python
    if (-not $python) { throw 'Python is still not found. Open a new terminal and run setup again.' }
  }
  Write-Host 'Preparing Python ...'
  & $python -m venv (Join-Path $root '.venv')
  if ($LASTEXITCODE) { throw 'Could not create the Python environment' }
}
& $venvPython -m pip install --quiet --disable-pip-version-check -r (Join-Path $root 'kit\requirements.txt')
if ($LASTEXITCODE) { throw 'Could not install the Python packages' }
$options = @($args | ForEach-Object { $_ -replace '[\\]+$', '' })     # a path ending in \ would swallow the options after it
& $venvPython (Join-Path $PSScriptRoot 'setup\main.py') @options
exit $LASTEXITCODE
