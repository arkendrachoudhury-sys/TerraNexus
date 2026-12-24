$ErrorActionPreference = "Stop"

. (Join-Path $PSScriptRoot "common.ps1")

$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
$projectRoot = Join-Path $repoRoot "analysis\remote_sensing"
$environmentRoot = Get-RemoteSensingEnvironmentRoot -RepositoryRoot $repoRoot
$environmentFile = Join-Path $projectRoot "conda-environment.yml"
$condaLock = Join-Path $projectRoot "conda-lock-win-64.txt"
$pipLock = Join-Path $projectRoot "requirements-pip-win-py311.txt"

$launcher = Get-Command py -ErrorAction SilentlyContinue
if (-not $launcher) {
    throw "Python Launcher (py.exe) was not found. Python 3.11.9 is required."
}
$basePython = & py -3.11 -c "import platform; print(platform.python_version())"
if ($LASTEXITCODE -ne 0 -or $basePython -ne "3.11.9") {
    throw "Python 3.11.9 is required; the selected Python 3.11 interpreter is $basePython."
}
if (-not (Test-Path $pipLock)) {
    throw "Pinned pip dependency lock not found: $pipLock"
}

$condaExecutable = Get-RemoteSensingCondaExecutable
if (Test-Path $environmentRoot) {
    if (-not (Test-Path (Join-Path $environmentRoot "conda-meta\history"))) {
        throw "The requested environment path already exists and is not Conda-managed; it was left unchanged."
    }
} else {
    if (Test-Path $condaLock) {
        $createArguments = @("create", "--prefix", $environmentRoot, "--file", $condaLock, "--yes")
    } else {
        $createArguments = @("create", "--prefix", $environmentRoot, "--file", $environmentFile, "--yes")
    }
    & $condaExecutable @createArguments
    if ($LASTEXITCODE -ne 0) {
        throw "Conda environment creation failed. The backend environment was not modified."
    }
}

$pythonVersionOutput = & $condaExecutable run --prefix $environmentRoot python -c "import platform; print(platform.python_version())"
if ($LASTEXITCODE -ne 0 -or $pythonVersionOutput -ne "3.11.9") {
    throw "The Conda environment must use Python 3.11.9; found $pythonVersionOutput."
}

$pipArguments = @("run", "--prefix", $environmentRoot, "python", "-m", "pip", "install", "--no-deps", "--require-hashes", "-r", $pipLock)
& $condaExecutable @pipArguments
if ($LASTEXITCODE -ne 0) {
    throw "Installing the pinned Python packages failed; the backend environment was not modified."
}
$packageArguments = @("run", "--prefix", $environmentRoot, "python", "-m", "pip", "install", "--no-deps", "--editable", $projectRoot)
& $condaExecutable @packageArguments
if ($LASTEXITCODE -ne 0) {
    throw "Installing the remote-sensing package failed."
}

$kernelName = "terranexus-remote-sensing-py311"
$kernelJson = Join-Path $env:APPDATA "jupyter\kernels\$kernelName\kernel.json"
$kernelArguments = @("run", "--prefix", $environmentRoot, "python", "-m", "ipykernel", "install", "--user", "--name", $kernelName, "--display-name", "TerraNexus Remote Sensing (Python 3.11)")
if (Test-Path $kernelJson) {
    $existingKernel = Get-Content $kernelJson -Raw | ConvertFrom-Json
    $existingPython = [System.IO.Path]::GetFullPath($existingKernel.argv[0])
    $targetPython = [System.IO.Path]::GetFullPath((Join-Path $environmentRoot "python.exe"))
    if ($existingPython -ne $targetPython) {
        throw "Jupyter kernel '$kernelName' already points to another interpreter; it was not overwritten."
    }
    $kernelArguments += "--replace"
}
& $condaExecutable @kernelArguments
if ($LASTEXITCODE -ne 0) {
    throw "Jupyter kernel registration failed."
}

Write-Output "Remote-sensing Conda environment ready: $environmentRoot"
