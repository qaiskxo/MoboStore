param(
    [string]$Message = ""
)

$ErrorActionPreference = "Stop"
Set-Location "C:\Users\dev19\MoboStore"

# Keep sparse-checkout placeholder intact if Git reports it deleted
if (git status --porcelain | Select-String -Pattern '^\s*D\s+screenshots/null$') {
    git checkout -- screenshots/null 2>$null
}

# Pull latest GitHub Actions updates (e.g. extracted icons & catalog.json)
git pull --rebase --autostash origin main

# Stage changes (excluding screenshots/null)
git add -A -- ':!screenshots/null'

$staged = git diff --cached --name-only
if (-not $staged) {
    Write-Host "Already in sync with origin/main."
    exit 0
}

if (-not $Message) {
    $stamp = Get-Date -Format "yyyy-MM-dd HH:mm"
    $Message = "Sync MoboStore ($stamp)"
}

git commit -m $Message
git push origin main
Write-Host "Synced with origin/main."