[CmdletBinding()]
param(
    [string]$RepoRoot = 'X:\hermes-router-orchestrator',
    [string]$HermesHome = 'E:\hermes',
    [string]$PatchPath = (Join-Path $env:USERPROFILE 'Downloads\Hermes-Model-Intelligence-Implementation.patch')
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

function Invoke-GitChecked {
    param([Parameter(Mandatory = $true)][string[]]$GitArgs)
    & git -C $RepoRoot @GitArgs
    if ($LASTEXITCODE -ne 0) {
        throw "git $($GitArgs -join ' ') failed with exit code $LASTEXITCODE"
    }
}

function Get-GitStatusLines {
    $lines = @(& git -C $RepoRoot status --porcelain=v1 --untracked-files=all --no-renames)
    if ($LASTEXITCODE -ne 0) { throw 'Could not read Git status.' }
    return $lines
}

function Get-StatusPath {
    param([Parameter(Mandatory = $true)][string]$StatusLine)
    if ($StatusLine.Length -lt 4) { return '' }
    return $StatusLine.Substring(3)
}

function Get-StatusOutsidePatch {
    param(
        [Parameter(Mandatory = $true)][AllowEmptyCollection()][string[]]$StatusLines,
        [Parameter(Mandatory = $true)][string[]]$PatchFiles
    )
    $outside = @()
    foreach ($line in $StatusLines) {
        $path = Get-StatusPath -StatusLine $line
        if ($PatchFiles -notcontains $path) { $outside += $line }
    }
    return @($outside | Sort-Object)
}

$expectedBranch = 'mission/router-operational-value-and-right-sizing'
$expectedHead = 'e94471b2c7cd491296667a85ada7b11c6001a564'

if (-not (Test-Path -LiteralPath $RepoRoot -PathType Container)) {
    throw "Repository not found: $RepoRoot"
}
if (-not (Test-Path -LiteralPath $HermesHome -PathType Container)) {
    throw "HERMES_HOME not found: $HermesHome. Pass the actual active Hermes profile path explicitly."
}
if (-not (Test-Path -LiteralPath $PatchPath -PathType Leaf)) {
    throw "Patch not found: $PatchPath"
}

$branch = (& git -C $RepoRoot branch --show-current).Trim()
if ($LASTEXITCODE -ne 0) { throw 'Could not read current Git branch.' }
$head = (& git -C $RepoRoot rev-parse HEAD).Trim()
if ($LASTEXITCODE -ne 0) { throw 'Could not read current Git HEAD.' }
if ($branch -ne $expectedBranch) { throw "Wrong branch '$branch'; expected '$expectedBranch'. No changes made." }
if ($head -ne $expectedHead) { throw "Wrong HEAD '$head'; expected '$expectedHead'. No changes made." }

# This allowlist is intentionally exact. The supplied patch must contain only
# these five paths; it must never be used as a general-purpose repo patch.
$expectedFiles = @(
    'router/intelligence.py',
    'skills/model-intelligence/SKILL.md',
    'skills/model-intelligence/worker.py',
    'tests/test_model_intelligence_e2e.py',
    'tests/test_model_intelligence_workflow.py'
)
$expectedSorted = @($expectedFiles | Sort-Object)

$patchNumstat = @(& git -C $RepoRoot apply --numstat $PatchPath)
if ($LASTEXITCODE -ne 0) { throw 'Could not parse the supplied patch with git apply --numstat.' }
$patchFiles = @()
foreach ($row in $patchNumstat) {
    $parts = $row -split "`t"
    if ($parts.Count -lt 3) { throw "Unexpected patch numstat row: $row" }
    $patchFiles += $parts[-1]
}
$patchSorted = @($patchFiles | Sort-Object -Unique)
if (Compare-Object -ReferenceObject $expectedSorted -DifferenceObject $patchSorted) {
    throw "Patch path set does not match the approved five-file allowlist. Patch paths:`n$($patchSorted -join "`n")"
}

$statusBefore = @(Get-GitStatusLines)
$overlap = @()
foreach ($line in $statusBefore) {
    $path = Get-StatusPath -StatusLine $line
    if ($expectedFiles -contains $path) { $overlap += $line }
}
$outsideBefore = @(Get-StatusOutsidePatch -StatusLines $statusBefore -PatchFiles $expectedFiles)

Write-Host "Verified repository: $branch @ $head" -ForegroundColor Green
Write-Host "Target Hermes profile: $HermesHome"
Write-Host "Patch: $PatchPath"
Write-Host "Approved patch paths: $($expectedFiles.Count)"
if ($outsideBefore.Count -gt 0) {
    Write-Host "Preserving $($outsideBefore.Count) pre-existing Git status entr(y/ies) outside the patch; none will be staged, stashed, cleaned, or overwritten." -ForegroundColor Yellow
}

# Git's expected non-zero result from --reverse --check means that the patch is
# not yet applied (for example, a newly-added test file does not exist yet).
# PowerShell 7 can promote native stderr to NativeCommandError when
# $ErrorActionPreference is Stop. Probe commands therefore capture both streams
# with Continue locally and make the decision from Git's actual exit code.
function Invoke-GitProbe {
    param([Parameter(Mandatory = $true)][string[]]$GitArgs)

    $savedPreference = $ErrorActionPreference
    try {
        $ErrorActionPreference = 'Continue'
        $rawProbeOutput = @(& git -C $RepoRoot @GitArgs 2>&1)
        $probeExit = $LASTEXITCODE
        $probeOutput = @($rawProbeOutput | ForEach-Object { $_.ToString() })
        return [pscustomobject]@{
            ExitCode = $probeExit
            Output = $probeOutput
        }
    } finally {
        $ErrorActionPreference = $savedPreference
    }
}

# Existing changes outside the patch paths are safe and are preserved. Changes
# inside target paths are accepted only when the exact reverse patch validates
# (the patch is already present); otherwise the script fails closed.
$reverseProbe = Invoke-GitProbe -GitArgs @('apply', '--reverse', '--check', $PatchPath)
if ($reverseProbe.ExitCode -eq 0) {
    Write-Host 'The patch is already applied (reverse-check passed); skipping patch application.' -ForegroundColor Green
} else {
    if ($overlap.Count -gt 0) {
        throw "Patch target files contain changes, but they are not the supplied patch. No patch or profile changes were made:`n$($overlap -join "`n")"
    }
    $forwardProbe = Invoke-GitProbe -GitArgs @('apply', '--check', $PatchPath)
    if ($forwardProbe.ExitCode -ne 0) {
        $details = $forwardProbe.Output -join "`n"
        throw "Patch does not apply cleanly to the approved base (git exit $($forwardProbe.ExitCode)). No patch or profile changes were made.`n$details"
    }
    Invoke-GitChecked -GitArgs @('apply', $PatchPath)
    Write-Host 'Patch applied to the canonical checkout.' -ForegroundColor Green
}

$statusAfter = @(Get-GitStatusLines)
$outsideAfter = @(Get-StatusOutsidePatch -StatusLines $statusAfter -PatchFiles $expectedFiles)
$outsideDifference = @(Compare-Object -ReferenceObject $outsideBefore -DifferenceObject $outsideAfter)
if ($outsideDifference.Count -gt 0) {
    throw "Git status outside the approved patch paths changed unexpectedly. Stop before profile sync and inspect the worktree:`n$($outsideDifference | Out-String)"
}
Invoke-GitChecked -GitArgs (@('diff', '--check', '--') + $expectedFiles)

# Back up only code/config files that desktop_router/install.py overwrites.
$stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
$backupRoot = Join-Path $env:USERPROFILE "Desktop\hro-model-intelligence-backup-$stamp"
$targets = @(
    (Join-Path $HermesHome 'plugins/advanced-router-orc/plugin.yaml'),
    (Join-Path $HermesHome 'plugins/advanced-router-orc/__init__.py'),
    (Join-Path $HermesHome 'plugins/advanced-router-orc/worker.py'),
    (Join-Path $HermesHome 'plugins/advanced-router-orc/workspace.py'),
    (Join-Path $HermesHome 'plugins/advanced-router-orc/delivery.py'),
    (Join-Path $HermesHome 'plugins/advanced-router-orc/runtime/wp2a_entry_point.py'),
    (Join-Path $HermesHome 'plugins/advanced-router-orc/runtime/wp2a_fixture.py'),
    (Join-Path $HermesHome 'skills/advanced-router-orc/SKILL.md'),
    (Join-Path $HermesHome 'skills/model-intelligence/SKILL.md'),
    (Join-Path $HermesHome 'skills/model-intelligence/worker.py')
)
foreach ($subdir in @('router', 'orchestrator')) {
    $dir = Join-Path $HermesHome "plugins/advanced-router-orc/runtime/$subdir"
    if (Test-Path -LiteralPath $dir -PathType Container) {
        $targets += @(Get-ChildItem -LiteralPath $dir -File -Filter '*.py' -Recurse | ForEach-Object { $_.FullName })
    }
}
$existingTargets = @($targets | Where-Object { Test-Path -LiteralPath $_ -PathType Leaf } | Sort-Object -Unique)
if ($existingTargets.Count -gt 0) {
    New-Item -ItemType Directory -Path $backupRoot -Force | Out-Null
    foreach ($source in $existingTargets) {
        $relative = $source.Substring($HermesHome.TrimEnd('\').Length).TrimStart('\')
        $destination = Join-Path $backupRoot $relative
        $parent = Split-Path -Parent $destination
        New-Item -ItemType Directory -Path $parent -Force | Out-Null
        Copy-Item -LiteralPath $source -Destination $destination -Force
    }
    Write-Host "Existing installed code backed up to: $backupRoot" -ForegroundColor Green
} else {
    Write-Host 'No previous installer-owned files found; no backup was needed.'
}

$env:HERMES_HOME = $HermesHome
$env:PYTHONDONTWRITEBYTECODE = '1'
Push-Location $RepoRoot
try {
    & python -B desktop_router/install.py --sync
    if ($LASTEXITCODE -ne 0) { throw "Hermes profile sync failed with exit code $LASTEXITCODE" }
} finally {
    Pop-Location
}

$checks = @(
    @{ Source = (Join-Path $RepoRoot 'skills/model-intelligence/SKILL.md'); Installed = (Join-Path $HermesHome 'skills/model-intelligence/SKILL.md') },
    @{ Source = (Join-Path $RepoRoot 'skills/model-intelligence/worker.py'); Installed = (Join-Path $HermesHome 'skills/model-intelligence/worker.py') },
    @{ Source = (Join-Path $RepoRoot 'router/intelligence.py'); Installed = (Join-Path $HermesHome 'plugins/advanced-router-orc/runtime/router/intelligence.py') }
)
foreach ($item in $checks) {
    if (-not (Test-Path -LiteralPath $item.Installed -PathType Leaf)) {
        throw "Expected installed file is missing: $($item.Installed)"
    }
    $sourceHash = (Get-FileHash -Algorithm SHA256 -LiteralPath $item.Source).Hash
    $installedHash = (Get-FileHash -Algorithm SHA256 -LiteralPath $item.Installed).Hash
    if ($sourceHash -ne $installedHash) {
        throw "Installed file hash mismatch: $($item.Installed)"
    }
    Write-Host ("Verified SHA256 {0}: {1}" -f $item.Installed, $installedHash)
}

Write-Host ''
Write-Host 'Patch applied and Model Intelligence files synced successfully.' -ForegroundColor Green
Write-Host 'Pre-existing changes outside the five allowlisted files were preserved.'
Write-Host 'No commit, push, provider request, quota probe, or Main Model change was performed.'
Write-Host 'Next: if needed run `hermes plugins enable advanced-router-orc` for this HERMES_HOME, then fully close and relaunch Hermes Desktop and open a NEW chat.'
Write-Host 'Do not run proposal/approval/activation in this first Host smoke; use the read-only inventory scenario first.'
