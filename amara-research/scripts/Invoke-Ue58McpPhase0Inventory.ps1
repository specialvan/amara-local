param(
    [string]$Uri = "http://127.0.0.1:8585/mcp",
    [string]$OutPath = "docs/ue5-ai-mcp/reports/phase0-inventory.latest.json",
    [int]$AssetLimit = 40,
    [int]$ActorLimit = 80,
    [switch]$IncludeSlateSnapshot
)

$ErrorActionPreference = "Stop"
$ProtocolVersion = "2025-11-25"
$NextId = 1

function New-RequestId {
    $script:NextId += 1
    return $script:NextId
}

function Invoke-McpPost {
    param(
        [hashtable]$Body,
        [hashtable]$Headers
    )

    $json = $Body | ConvertTo-Json -Depth 100 -Compress
    return Invoke-WebRequest -Uri $Uri -Method Post -Body $json -ContentType "application/json" -Headers $Headers -TimeoutSec 120
}

function Read-McpSseResult {
    param(
        [string]$Content,
        [int]$Id
    )

    $events = @()
    foreach ($line in ($Content -split "`r?`n")) {
        if ($line -like "data: *") {
            $events += ($line.Substring(6) | ConvertFrom-Json)
        }
    }

    return ($events | Where-Object { $_.id -eq $Id } | Select-Object -First 1)
}

function New-McpSession {
    $id = New-RequestId
    $init = Invoke-McpPost -Headers @{ Accept = "application/json, text/event-stream" } -Body @{
        jsonrpc = "2.0"
        id = $id
        method = "initialize"
        params = @{
            protocolVersion = $ProtocolVersion
            capabilities = @{}
            clientInfo = @{
                name = "ue58-phase0-inventory"
                version = "0.1"
            }
        }
    }

    $session = $init.Headers["Mcp-Session-Id"]
    if (-not $session) {
        throw "MCP initialize did not return Mcp-Session-Id."
    }

    $headers = @{
        Accept = "application/json, text/event-stream"
        "Mcp-Session-Id" = $session
        "Mcp-Protocol-Version" = $ProtocolVersion
    }

    Invoke-McpPost -Headers $headers -Body @{
        jsonrpc = "2.0"
        method = "notifications/initialized"
        params = @{}
    } | Out-Null

    return @{
        SessionId = $session
        Headers = $headers
        Initialize = ($init.Content | ConvertFrom-Json)
    }
}

function Invoke-McpTool {
    param(
        [hashtable]$Session,
        [string]$Name,
        [hashtable]$Arguments
    )

    $id = New-RequestId
    $response = Invoke-McpPost -Headers $Session.Headers -Body @{
        jsonrpc = "2.0"
        id = $id
        method = "tools/call"
        params = @{
            name = $Name
            arguments = $Arguments
        }
    }

    $result = Read-McpSseResult -Content $response.Content -Id $id
    if (-not $result) {
        throw "No JSON-RPC result event found for tool '$Name' id $id."
    }

    return $result
}

function Invoke-McpToolText {
    param(
        [hashtable]$Session,
        [string]$Name,
        [hashtable]$Arguments
    )

    $result = Invoke-McpTool -Session $Session -Name $Name -Arguments $Arguments
    if ($result.error) {
        return @{
            ok = $false
            error = $result.error
            text = $null
            value = $null
        }
    }

    $text = $result.result.content[0].text
    $value = $null
    if ($text) {
        try {
            $value = $text | ConvertFrom-Json
        }
        catch {
            $value = $text
        }
    }

    return @{
        ok = $true
        error = $null
        text = $text
        value = $value
    }
}

function Limit-Array {
    param(
        [object]$Items,
        [int]$Limit
    )

    $array = @($Items)
    return @{
        count = $array.Count
        sample = @($array | Select-Object -First $Limit)
    }
}

$session = New-McpSession

$loadedToolsets = @()
foreach ($toolsetName in @(
    "toolset_registry.toolsets.core.asset.AssetTools",
    "toolset_registry.toolsets.core.scene.SceneTools",
    "ToolsetRegistry.EditorAppToolset",
    "SlateInspectorToolset.SlateInspectorToolset"
)) {
    $loaded = Invoke-McpToolText -Session $session -Name "load_toolset" -Arguments @{ toolset_name = $toolsetName }
    $loadedToolsets += @{
        toolset = $toolsetName
        ok = $loaded.ok
        message = $loaded.text
    }
}

$currentLevel = Invoke-McpToolText -Session $session -Name "toolset_registry.toolsets.core.scene.SceneTools.get_current_level" -Arguments @{}
$actors = Invoke-McpToolText -Session $session -Name "toolset_registry.toolsets.core.scene.SceneTools.find_actors" -Arguments @{
    root = $null
    glob = "*"
    actor_type = $null
    tag = ""
}
$assets = Invoke-McpToolText -Session $session -Name "toolset_registry.toolsets.core.asset.AssetTools.find_assets" -Arguments @{
    folder_path = "/Game"
    name = ""
    asset_type = $null
    recursive = $true
}
$openAssets = Invoke-McpToolText -Session $session -Name "ToolsetRegistry.EditorAppToolset.GetOpenAssets" -Arguments @{}
$camera = Invoke-McpToolText -Session $session -Name "ToolsetRegistry.EditorAppToolset.GetCameraTransform" -Arguments @{}
$windows = Invoke-McpToolText -Session $session -Name "SlateInspectorToolset.SlateInspectorToolset.Windows" -Arguments @{
    action = "list"
    index = -1
}

$snapshot = $null
if ($IncludeSlateSnapshot) {
    $snapshot = Invoke-McpToolText -Session $session -Name "SlateInspectorToolset.SlateInspectorToolset.Snapshot" -Arguments @{
        ref = ""
        maxDepth = 4
        bIncludeSourceLocations = $false
    }
}

$actorValues = @()
if ($actors.value -and $actors.value.returnValue) {
    $actorValues = @($actors.value.returnValue)
}

$assetValues = @()
if ($assets.value -and $assets.value.returnValue) {
    $assetValues = @($assets.value.returnValue)
}

$report = [ordered]@{
    generatedAt = (Get-Date).ToString("o")
    uri = $Uri
    protocolVersion = $session.Initialize.result.protocolVersion
    sessionIdPresent = [bool]$session.SessionId
    loadedToolsets = $loadedToolsets
    readOnlyCalls = [ordered]@{
        currentLevel = $currentLevel.value
        actors = Limit-Array -Items $actorValues -Limit $ActorLimit
        assets = Limit-Array -Items $assetValues -Limit $AssetLimit
        openAssets = $openAssets.value
        editorCamera = $camera.value
        slateWindows = $windows.value
        slateSnapshot = if ($snapshot) {
            @{
                included = $true
                textLength = if ($snapshot.text) { $snapshot.text.Length } else { 0 }
                text = $snapshot.text
            }
        } else {
            @{
                included = $false
            }
        }
    }
    notes = @(
        "This script only performs MCP initialize, load_toolset, and read-only inventory calls.",
        "It does not create, move, delete, save, or modify UE assets.",
        "SceneTools.find_actors uses an empty tag string to list all actors because the schema marks tag as required."
    )
}

$outDirectory = Split-Path -Parent $OutPath
if ($outDirectory) {
    New-Item -ItemType Directory -Force -Path $outDirectory | Out-Null
}

$report | ConvertTo-Json -Depth 100 | Set-Content -LiteralPath $OutPath -Encoding UTF8

Write-Output "WROTE=$OutPath"
Write-Output "PROTOCOL=$($report.protocolVersion)"
Write-Output "ACTOR_COUNT=$($report.readOnlyCalls.actors.count)"
Write-Output "ASSET_COUNT=$($report.readOnlyCalls.assets.count)"
Write-Output "SLATE_SNAPSHOT_INCLUDED=$($report.readOnlyCalls.slateSnapshot.included)"
