param(
    [switch]$DryRun
)

$repo = $PSScriptRoot
$py = Get-Command python -ErrorAction SilentlyContinue
$git = Get-Command git -ErrorAction SilentlyContinue

if (-not $py) {
    Write-Host "[FAIL] 未找到 python，请先安装 Python 3 并加入 PATH。" -ForegroundColor Red
    exit 1
}
if (-not $git) {
    Write-Host "[WARN] 未找到 git；dev-standard 的部分接入/备份功能需要 Git。" -ForegroundColor Yellow
}

$userPath = [Environment]::GetEnvironmentVariable("Path", "User")
$parts = @()
if ($userPath) { $parts = $userPath.Split(';', [System.StringSplitOptions]::RemoveEmptyEntries) }
$already = $parts -contains $repo

if ($already) {
    Write-Host "[OK] 已在用户 PATH 中：$repo"
    exit 0
}

if ($DryRun) {
    Write-Host "[DRY-RUN] 将把以下目录加入用户 PATH：$repo"
    exit 0
}

$newPath = if ($userPath) { "$repo;$userPath" } else { $repo }
[Environment]::SetEnvironmentVariable("Path", $newPath, "User")
Write-Host "[OK] 已加入用户 PATH：$repo"
Write-Host "[NEXT] 重新打开终端后运行 devstd --help；或直接运行 python `"$repo\scripts\devstd.py`" --help"
