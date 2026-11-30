# Phase 9, experiment 1: the frozen hard task with Haiku 5.5. 5 sessions per run, into benchmark/runs-hard-haiku.
# -Pilot runs only round 1 of baseline and workbench to calibrate cost and time.
# Needs CLAUDE_CODE_OAUTH_TOKEN in this shell (no spaces; claude setup-token).
param([switch]$Pilot)
$ErrorActionPreference = "Stop"
if (-not $env:CLAUDE_CODE_OAUTH_TOKEN) { throw "set CLAUDE_CODE_OAUTH_TOKEN first (claude setup-token)" }
if ($env:CLAUDE_CODE_OAUTH_TOKEN -match "\s") { throw "the token has whitespace; remove it" }
Set-Location (Split-Path $PSScriptRoot)
$model = "claude-haiku-5-5"
$dir = "benchmark/runs-hard-haiku"
$rounds = if ($Pilot) { 1 } else { 1, 2, 3 }
foreach ($round in $rounds) {
    $arms = if ($round % 2 -eq 1) { "baseline", "workbench", "lean" } else { "workbench", "lean", "baseline" }
    if ($Pilot) { $arms = "baseline", "workbench" }
    foreach ($arm in $arms) {
        if (Test-Path "$dir/hard-$arm-r$round") { Write-Host "skip hard-$arm-r$round (already run)"; continue }
        python benchmark/runner/run_hard.py --arm $arm --round $round --model $model --runs-dir $dir
        $run = Get-Content "$dir/hard-$arm-r$round/run.json" -Raw | ConvertFrom-Json
        $text = Get-Content "$dir/hard-$arm-r$round/stream-s$($run.stages.Count)-*.jsonl" -Raw
        if ($run.stop_reason -like "*error*" -and $text -match '"api_error_status":(429|401|5\d\d)') {
            Write-Host "STOP: hard-$arm-r$round hit an API error (rate limit, auth or server). Move that run folder out of $dir and run this script again later."
            exit 1
        }
        if ($run.stop_reason -like "*INVALID_MODEL*") {
            Write-Host "STOP: hard-$arm-r$round used a model other than $model ($($run.stop_reason))."
            exit 1
        }
        foreach ($k in 1, 2, 3, 4, 5) {
            $scoreArgs = @("--run", "$dir/hard-$arm-r$round/s$k")
            if ($k -lt 5) { $scoreArgs += "--skip-mutation" }
            if (Test-Path "$dir/hard-$arm-r$round/s$k") { python benchmark/runner/score.py @scoreArgs }
        }
    }
}
python benchmark/runner/report_hard.py --runs-dir $dir
