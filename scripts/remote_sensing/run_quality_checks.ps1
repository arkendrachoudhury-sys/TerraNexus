. (Join-Path $PSScriptRoot "common.ps1")

$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
$projectRoot = Join-Path $repoRoot "analysis\remote_sensing"
Push-Location $projectRoot
try {
    Invoke-RemoteSensingEnvironment `
        -RepositoryRoot $repoRoot `
        -CommandArguments @("python", "-m", "ruff", "check", ".")
    Invoke-RemoteSensingEnvironment `
        -RepositoryRoot $repoRoot `
        -CommandArguments @("python", "-m", "ruff", "format", "--check", ".")
    Invoke-RemoteSensingEnvironment `
        -RepositoryRoot $repoRoot `
        -CommandArguments @("python", "-m", "mypy", "--config-file", "pyproject.toml", ".")
} finally {
    Pop-Location
}
