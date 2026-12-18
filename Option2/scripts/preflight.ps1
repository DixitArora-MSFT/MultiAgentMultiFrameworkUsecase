[CmdletBinding()]
param()

$ErrorActionPreference = 'Stop'

foreach ($tool in @('git', 'az', 'azd')) {
    if (-not (Get-Command $tool -ErrorAction SilentlyContinue)) {
        throw "Missing prerequisite '$tool'. See Option2/SETUP.md; nothing was installed."
    }
}

$mode = if ([string]::IsNullOrEmpty($env:CONTENT_FACTORY_MODE)) { 'lab' } else { $env:CONTENT_FACTORY_MODE }
if ($mode -cnotin @('lab', 'full')) {
    throw "CONTENT_FACTORY_MODE must be 'lab' or 'full' (received '$mode')."
}

$config = Get-Content (Join-Path $PSScriptRoot '..\azure.yaml') -Raw
$hasGpuService = $config -cmatch '(?m)^  tts-server:\s*$'
if (($mode -eq 'full') -ne $hasGpuService) {
    throw 'Full mode requires CONTENT_FACTORY_MODE=full AND uncommenting the tts-server service in azure.yaml. Keep that service commented in lab mode. See SETUP.md.'
}

if ($mode -eq 'full') {
    foreach ($voice in @('host-female', 'guest-male')) {
        $path = Join-Path $PSScriptRoot "..\Lab\src\tts-server\voice_samples\$voice.wav"
        if (-not (Test-Path $path -PathType Leaf) -or (Get-Item $path).Length -eq 0) {
            throw "Full mode requires a nonempty, licensed voice sample at '$path' before building. This repository does not supply voice recordings. See SETUP.md."
        }
    }
}

foreach ($name in @('AZURE_OPENAI_MODEL_CAPACITY', 'AZURE_OPENAI_TTS_MODEL_CAPACITY')) {
    $value = [Environment]::GetEnvironmentVariable($name)
    if (-not [string]::IsNullOrEmpty($value)) {
        $capacity = 0
        if (-not [int]::TryParse($value, [ref]$capacity) -or $capacity -lt 1) {
            throw "$name must be a positive integer in the selected model SKU's capacity units."
        }
    }
}

if ($env:AZURE_BASE_NAME -and $env:AZURE_BASE_NAME -cnotmatch '^[a-z][a-z0-9]{1,11}$') {
    throw 'AZURE_BASE_NAME must be 2-12 lowercase letters/digits, starting with a letter.'
}

Write-Host "Offline configuration checks passed (mode: $mode). No Azure access was performed."
Write-Host 'Before azd up: verify target subscription, provider registration, role-assignment rights, sandbox preview access, region/model availability and quota; full mode also needs GPU quota and XTTS license review. See SETUP.md.'
