param(
    [string]$Python = "python",
    [string]$ISCC = "ISCC.exe"
)
$ErrorActionPreference = "Stop"
Set-Location (Split-Path $PSScriptRoot -Parent)
$Python = (Get-Command $Python -ErrorAction Stop).Source
if ($ISCC -eq "ISCC.exe" -and !(Get-Command $ISCC -ErrorAction SilentlyContinue)) {
    $ISCC = Join-Path ${env:ProgramFiles(x86)} "Inno Setup 6\ISCC.exe"
}
$ISCC = (Get-Command $ISCC -ErrorAction Stop).Source
& $Python -B WOMic-BangBang/check_panel.py
if ($LASTEXITCODE) { throw "Panel checks failed" }
Push-Location WOMic-BangBang
try {
    & $Python -B -m PyInstaller --noconfirm --distpath ../dist --workpath ../build WOMic-BangBang.spec
    if ($LASTEXITCODE) { throw "Application build failed" }
} finally { Pop-Location }
& $Python -B packaging/notices.py dist/WOMic-BangBang
if ($LASTEXITCODE) { throw "Could not collect component notices" }
& $ISCC /Q packaging/WOMic-BangBang.iss
if ($LASTEXITCODE) { throw "Installer build failed" }
Get-ChildItem release/WOMic-BangBang-Setup-v*.exe | ForEach-Object {
    $hash = (Get-FileHash -Algorithm SHA256 -LiteralPath $_.FullName).Hash
    "$hash  $($_.Name)" | Set-Content -Encoding ascii -LiteralPath ($_.FullName + ".sha256")
}
