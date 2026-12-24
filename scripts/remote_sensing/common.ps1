$ErrorActionPreference = "Stop"

function Get-RemoteSensingEnvironmentRoot {
    param(
        [Parameter(Mandatory = $true)]
        [string]$RepositoryRoot
    )

    $workspaceName = Split-Path -Leaf $RepositoryRoot
    return Join-Path (Join-Path $env:LOCALAPPDATA $workspaceName) "remote-sensing-py311"
}

function Get-RemoteSensingCondaExecutable {
    $micromamba = Get-Command micromamba -ErrorAction SilentlyContinue
    if ($micromamba) {
        return $micromamba.Source
    }

    $localMicromamba = Join-Path $env:LOCALAPPDATA "micromamba\micromamba.exe"
    if (Test-Path $localMicromamba) {
        return $localMicromamba
    }

    $conda = Get-Command conda -ErrorAction SilentlyContinue
    if ($conda) {
        return $conda.Source
    }

    throw "Micromamba or Conda was not found. Install Miniforge/Micromamba and retry."
}

function Invoke-RemoteSensingEnvironment {
    param(
        [Parameter(Mandatory = $true)]
        [string]$RepositoryRoot,
        [Parameter(Mandatory = $true)]
        [string[]]$CommandArguments
    )

    $environmentRoot = Get-RemoteSensingEnvironmentRoot -RepositoryRoot $RepositoryRoot
    if (-not (Test-Path (Join-Path $environmentRoot "conda-meta\history"))) {
        throw "Conda environment not found at $environmentRoot. Run the remote-sensing setup task first."
    }

    $runner = Get-RemoteSensingCondaExecutable
    $arguments = @("run", "--prefix", $environmentRoot) + $CommandArguments
    & $runner @arguments
    if ($LASTEXITCODE -ne 0) {
        throw "Remote-sensing environment command failed with exit code $LASTEXITCODE."
    }
}
