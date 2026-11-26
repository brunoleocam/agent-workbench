# Re-measure the long task for the plugin arms after the re-entry fix (reentry.py, PR 22).
# Baseline is not re-run: it does not load the plugin; its runs stay in benchmark/runs-long.
# Needs CLAUDE_CODE_OAUTH_TOKEN in this shell (no spaces).
$ErrorActionPreference = "Stop"
if (-not $env:CLAUDE_CODE_OAUTH_TOKEN) { throw "set CLAUDE_CODE_OAUTH_TOKEN first (claude setup-token)" }
if ($env:CLAUDE_CODE_OAUTH_TOKEN -match "\s") { throw "the token has whitespace; remove it" }
Set-Location (Split-Path $PSScriptRoot)
foreach ($round in 1, 2, 3) {
    foreach ($arm in "workbench", "lean") {
        if (Test-Path "benchmark/runs-long-v2/long-$arm-r$round") { Write-Host "skip long-$arm-r$round"; continue }
        python benchmark/runner/run_long.py --arm $arm --round $round --runs-dir benchmark/runs-long-v2
        foreach ($k in 1, 2, 3) {
            $scoreArgs = @("--run", "benchmark/runs-long-v2/long-$arm-r$round/s$k")
            if ($k -lt 3) { $scoreArgs += "--skip-mutation" }
            if (Test-Path "benchmark/runs-long-v2/long-$arm-r$round/s$k") { python benchmark/runner/score.py @scoreArgs }
        }
    }
}
python benchmark/runner/report_long.py --runs-dir benchmark/runs-long-v2
python benchmark/runner/spec_drift.py benchmark/runs-long benchmark/runs-long-v2
