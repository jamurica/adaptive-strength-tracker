<#
.SYNOPSIS
Creates a desktop shortcut that starts the Adaptive Strength Tracker.

.DESCRIPTION
The shortcut runs scripts\start.ps1 of this copy of the repository, with the icon of AST. Run the
script again after you move the repository: it updates its own shortcut. It changes nothing else, and
it does not replace a file of the same name that is not its own.

.PARAMETER Folder
Where to put the shortcut. Default: your desktop.

.EXAMPLE
powershell -ExecutionPolicy Bypass -File scripts\create_shortcut.ps1
#>
[CmdletBinding()]
param(
    [string]$Folder = [Environment]::GetFolderPath('Desktop')
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$root = Split-Path -Parent $PSScriptRoot
$start = Join-Path $PSScriptRoot 'start.ps1'
$icon = Join-Path $PSScriptRoot 'ast.ico'
$powershell = Join-Path $env:SystemRoot 'System32\WindowsPowerShell\v1.0\powershell.exe'

if (-not $Folder -or -not (Test-Path -LiteralPath $Folder -PathType Container)) {
    Write-Host "There is no folder '$Folder'. Choose another one with -Folder." -ForegroundColor Red
    exit 1
}
$directory = (Resolve-Path -LiteralPath $Folder).ProviderPath
$name = 'Adaptive Strength Tracker.lnk'
$path = Join-Path $directory $name

# The shell object reads and writes every letter of a path. WScript.Shell fails for some of them.
$existed = Test-Path -LiteralPath $path
if (-not $existed) { New-Item -ItemType File -Path $path | Out-Null }
$saved = $false
try {
    $item = (New-Object -ComObject Shell.Application).NameSpace($directory).ParseName($name)
    $shortcut = $item.GetLink
    if ($existed -and $shortcut.Arguments -notlike '*\scripts\start.ps1*') {
        Write-Host "$path exists and does not start AST, so it was left alone." -ForegroundColor Red
        exit 1
    }
    # A window that closes at once would hide why AST did not start, so it waits for a key then.
    $quoted = $start.Replace("'", "''")
    $shortcut.Path = $powershell
    $shortcut.Arguments = "-NoProfile -ExecutionPolicy Bypass -Command `"& '$quoted'; if (`$LASTEXITCODE) { Read-Host 'Press Enter to close this window' }`""
    $shortcut.WorkingDirectory = $root
    $shortcut.SetIconLocation($icon, 0)
    $shortcut.Description = 'Start the Adaptive Strength Tracker'
    $shortcut.Save($path)
    $saved = $true
} finally {
    if (-not $saved -and -not $existed) { Remove-Item -LiteralPath $path -Force -ErrorAction SilentlyContinue }
}
Write-Host "Shortcut created: $path" -ForegroundColor Green
