. (Join-Path $PSScriptRoot "common.ps1")

$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
$notebookDirectory = Join-Path $repoRoot "analysis\remote_sensing"
Invoke-RemoteSensingEnvironment `
    -RepositoryRoot $repoRoot `
    -CommandArguments @(
        "python", "-m", "jupyterlab", "--no-browser", "--notebook-dir", $notebookDirectory
    )
