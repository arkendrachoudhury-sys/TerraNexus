param(
    [ValidateSet("all", "gdal", "rasterio")]
    [string]$Component = "all"
)

. (Join-Path $PSScriptRoot "common.ps1")

$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
$verificationScript = Join-Path $PSScriptRoot "verify_environment.py"
$arguments = @("python", $verificationScript)
if ($Component -eq "gdal") {
    $arguments += "--gdal-only"
} elseif ($Component -eq "rasterio") {
    $arguments += "--rasterio-only"
}

Invoke-RemoteSensingEnvironment -RepositoryRoot $repoRoot -CommandArguments $arguments
