. (Join-Path $PSScriptRoot "common.ps1")

$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
$verificationScript = Join-Path $PSScriptRoot "verify_rasterio.py"
Invoke-RemoteSensingEnvironment `
    -RepositoryRoot $repoRoot `
    -CommandArguments @("python", $verificationScript)
