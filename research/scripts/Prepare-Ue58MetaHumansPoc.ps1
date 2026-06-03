param(
    [string]$SourceProject = "D:\epicgames\ueprojects\MetaHumans\MetaHumans.uproject",
    [string]$DestinationRoot = "D:\epicgames\ueprojects\MetaHumans_UE58_AI_PoC",
    [string]$McpUrl = "http://127.0.0.1:8585/mcp",
    [switch]$Execute,
    [switch]$Force,
    [switch]$WriteCodexConfig = $true
)

$ErrorActionPreference = "Stop"

function Assert-PathInside {
    param(
        [string]$Path,
        [string]$Parent
    )
    $resolvedParent = [System.IO.Path]::GetFullPath($Parent)
    $resolvedPath = [System.IO.Path]::GetFullPath($Path)
    if (-not $resolvedPath.StartsWith($resolvedParent, [System.StringComparison]::OrdinalIgnoreCase)) {
        throw "Resolved path '$resolvedPath' is not inside '$resolvedParent'."
    }
}

function Get-DirectorySizeBytes {
    param([string]$Path)
    if (-not (Test-Path -LiteralPath $Path)) {
        return 0
    }
    return (Get-ChildItem -LiteralPath $Path -Recurse -Force -ErrorAction SilentlyContinue | Measure-Object -Property Length -Sum).Sum
}

function Ensure-Plugin {
    param(
        [object]$Project,
        [string]$Name
    )

    $plugins = @()
    if ($Project.Plugins) {
        $plugins = @($Project.Plugins)
    }

    $existing = $plugins | Where-Object { $_.Name -eq $Name } | Select-Object -First 1
    if ($existing) {
        $existing.Enabled = $true
    }
    else {
        $plugins += [pscustomobject]@{
            Name = $Name
            Enabled = $true
        }
    }

    $Project.Plugins = $plugins
}

if (-not (Test-Path -LiteralPath $SourceProject)) {
    throw "Source project not found: $SourceProject"
}

$sourceProjectItem = Get-Item -LiteralPath $SourceProject
$sourceRoot = $sourceProjectItem.Directory.FullName
$sourceProjectName = [System.IO.Path]::GetFileNameWithoutExtension($sourceProjectItem.Name)
$destRootFull = [System.IO.Path]::GetFullPath($DestinationRoot)
$destProject = Join-Path $destRootFull "$sourceProjectName.uproject"

$excludedDirectories = @("Binaries", "DerivedDataCache", "Intermediate", "Saved")
$copyDirectories = @()
foreach ($dir in Get-ChildItem -LiteralPath $sourceRoot -Directory -Force) {
    if ($excludedDirectories -notcontains $dir.Name) {
        $copyDirectories += $dir.Name
    }
}

$rootFiles = Get-ChildItem -LiteralPath $sourceRoot -File -Force | Select-Object -ExpandProperty Name
$contentBytes = Get-DirectorySizeBytes (Join-Path $sourceRoot "Content")
$ddcBytes = Get-DirectorySizeBytes (Join-Path $sourceRoot "DerivedDataCache")

$plan = [ordered]@{
    sourceProject = $sourceProjectItem.FullName
    sourceRoot = $sourceRoot
    destinationRoot = $destRootFull
    destinationProject = $destProject
    mode = if ($Execute) { "execute" } else { "dry-run" }
    excludedDirectories = $excludedDirectories
    copiedDirectories = $copyDirectories
    copiedRootFiles = $rootFiles
    sourceContentSizeGB = [Math]::Round($contentBytes / 1GB, 2)
    skippedDerivedDataCacheSizeGB = [Math]::Round($ddcBytes / 1GB, 2)
    pluginsToEnsure = @(
        "ModelContextProtocol",
        "AllToolsets",
        "SequencerAnimMixerToolset",
        "NiagaraMRQ",
        "PythonScriptPlugin",
        "SequencerScripting",
        "MovieRenderPipeline"
    )
    codexConfig = if ($WriteCodexConfig) {
        Join-Path $destRootFull ".codex\config.toml"
    } else {
        $null
    }
}

if (-not $Execute) {
    $plan | ConvertTo-Json -Depth 20
    Write-Output "DRY_RUN_ONLY=True"
    Write-Output "Run again with -Execute to copy and patch the PoC project."
    return
}

if ((Test-Path -LiteralPath $destRootFull) -and -not $Force) {
    throw "Destination already exists: $destRootFull. Pass -Force only if you want to reuse this destination."
}

$projectsRoot = Split-Path -Parent $destRootFull
Assert-PathInside -Path $destRootFull -Parent $projectsRoot

New-Item -ItemType Directory -Force -Path $destRootFull | Out-Null

$excludeArgs = @()
if ($excludedDirectories.Count -gt 0) {
    $excludeArgs += "/XD"
    foreach ($dir in $excludedDirectories) {
        $excludeArgs += (Join-Path $sourceRoot $dir)
    }
}

$robocopyArgs = @(
    $sourceRoot,
    $destRootFull,
    "/E",
    "/COPY:DAT",
    "/DCOPY:DAT",
    "/R:2",
    "/W:2",
    "/NFL",
    "/NDL",
    "/NP"
) + $excludeArgs

& robocopy @robocopyArgs | Out-Null
$exitCode = $LASTEXITCODE
if ($exitCode -gt 7) {
    throw "Robocopy failed with exit code $exitCode."
}

if (-not (Test-Path -LiteralPath $destProject)) {
    throw "Copied project file not found: $destProject"
}

$project = Get-Content -LiteralPath $destProject -Raw | ConvertFrom-Json
$project.EngineAssociation = "5.8"
foreach ($pluginName in $plan.pluginsToEnsure) {
    Ensure-Plugin -Project $project -Name $pluginName
}

$project | ConvertTo-Json -Depth 20 | Set-Content -LiteralPath $destProject -Encoding UTF8

if ($WriteCodexConfig) {
    $codexDir = Join-Path $destRootFull ".codex"
    New-Item -ItemType Directory -Force -Path $codexDir | Out-Null
    $codexConfigPath = Join-Path $codexDir "config.toml"
    $toml = @"
[mcp_servers.unreal-mcp]
url = "$McpUrl"
"@
    Set-Content -LiteralPath $codexConfigPath -Value $toml -Encoding UTF8
}

$patched = Get-Content -LiteralPath $destProject -Raw | ConvertFrom-Json
$result = [ordered]@{
    destinationProject = $destProject
    engineAssociation = $patched.EngineAssociation
    pluginNames = @($patched.Plugins | ForEach-Object { $_.Name })
    robocopyExitCode = $exitCode
    codexConfig = if ($WriteCodexConfig) { Join-Path $destRootFull ".codex\config.toml" } else { $null }
}

$result | ConvertTo-Json -Depth 20
