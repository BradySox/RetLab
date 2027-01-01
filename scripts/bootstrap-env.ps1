[CmdletBinding()]
param(
    [switch]$Force
)

$ErrorActionPreference = "Stop"

function Write-Step {
    param([string]$Message)
    Write-Host "[RetLab] $Message"
}

function Test-Python314 {
    param([string]$PythonPath)
    if (-not (Test-Path -LiteralPath $PythonPath)) {
        return $false
    }

    try {
        $version = & $PythonPath -c "import sys; print(f'{sys.version_info[0]}.{sys.version_info[1]}')"
        return $version.Trim() -eq "3.14"
    } catch {
        return $false
    }
}

function Resolve-Python314 {
    $candidates = @(
        (Join-Path $PSScriptRoot "..\.python314\python.exe"),
        "C:\Users\brady\AppData\Local\Programs\Python\Python314\python.exe"
    )

    foreach ($candidate in $candidates) {
        $full = [System.IO.Path]::GetFullPath($candidate)
        if (Test-Python314 -PythonPath $full) {
            return $full
        }
    }

    try {
        $pyVersion = & py -3.14 -c "import sys; print(sys.executable)" 2>$null
        if ($LASTEXITCODE -eq 0 -and $pyVersion) {
            return $pyVersion.Trim()
        }
    } catch {
    }

    throw @"
Could not find a working Python 3.14 interpreter.

Tried:
  - repo-local .python314\python.exe
  - C:\Users\brady\AppData\Local\Programs\Python\Python314\python.exe
  - py -3.14

Install or repair Python 3.14 first, then rerun this script.
"@
}

$repoRoot = [System.IO.Path]::GetFullPath((Join-Path $PSScriptRoot ".."))
$venvDir = Join-Path $repoRoot ".venv"
$venvPython = Join-Path $venvDir "Scripts\python.exe"
$requirements = Join-Path $repoRoot "requirements.txt"

# IMPORTANT: A uv-created virtual environment can point at a base interpreter under
# tmp\uv-python. That directory is not a cache while .venv\pyvenv.cfg names it as
# `home`; deleting it leaves .venv\Scripts\python.exe present but unusable.
Write-Step "Locating Python 3.14..."
$python314 = Resolve-Python314
Write-Step "Using $python314"

if (Test-Path -LiteralPath $venvDir) {
    $rebuild = $Force
    if (-not $rebuild) {
        try {
            $venvVersion = & $venvPython -c "import sys; print(f'{sys.version_info[0]}.{sys.version_info[1]}')" 2>$null
            $rebuild = $venvVersion.Trim() -ne "3.14"
        } catch {
            $rebuild = $true
        }
    }

    if ($rebuild) {
        Write-Step "Removing stale .venv..."
        Remove-Item -LiteralPath $venvDir -Recurse -Force
    }
}

if (-not (Test-Path -LiteralPath $venvPython)) {
    Write-Step "Creating .venv..."
    & $python314 -m venv $venvDir
}

Write-Step "Upgrading pip..."
& $venvPython -m pip install --upgrade pip

Write-Step "Installing requirements..."
& $venvPython -m pip install -r $requirements

Write-Step "Done. Next run:"
Write-Host "  .\scripts\check-env.ps1"
