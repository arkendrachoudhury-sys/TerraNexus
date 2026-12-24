. (Join-Path $PSScriptRoot "common.ps1")

$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
$checkScript = Join-Path $PSScriptRoot "test_postgis.py"
Invoke-RemoteSensingEnvironment `
    -RepositoryRoot $repoRoot `
    -CommandArguments @("python", $checkScript)
