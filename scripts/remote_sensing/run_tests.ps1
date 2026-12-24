. (Join-Path $PSScriptRoot "common.ps1")

$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
$projectRoot = Join-Path $repoRoot "analysis\remote_sensing"
Push-Location $projectRoot
try {
    Invoke-RemoteSensingEnvironment `
        -RepositoryRoot $repoRoot `
        -CommandArguments @(
            "python", "-m", "pytest", "tests",
            "--cov=remote_sensing", "--cov-report=term-missing"
        )
} finally {
    Pop-Location
}
