<#
.SYNOPSIS
Starts the Adaptive Strength Tracker API and frontend on loopback and opens the tracker.

.DESCRIPTION
Starts the API (uvicorn) and the frontend (Vite) in this console, waits until both answer and
opens the tracker in the default browser. Ctrl+C stops both, and so does closing the window.
When either server stops on its own, the other one is stopped too.

When AST runs already on these ports, the script only opens it, so a second click on the desktop
shortcut (scripts\create_shortcut.ps1) does no harm.

The script runs no migration and changes no data. It uses the database of your settings
(AST_DATABASE_URL, .env or .ast-local\ast.sqlite3). Run the setup steps of docs\SETUP.md first.

.PARAMETER ApiPort
Port of the API on 127.0.0.1. Default 8000.

.PARAMETER ClientPort
Port of the frontend on 127.0.0.1. Default 5173.

.PARAMETER NoBrowser
Do not open the browser.

.PARAMETER Check
Start both servers, wait until both answer, then stop them and exit with code 0.

.PARAMETER TimeoutSeconds
How long to wait for both servers to answer. Default 60.

.EXAMPLE
powershell -ExecutionPolicy Bypass -File scripts\start.ps1
#>
[CmdletBinding()]
param(
    [ValidateRange(1024, 65535)][int]$ApiPort = 8000,
    [ValidateRange(1024, 65535)][int]$ClientPort = 5173,
    [switch]$NoBrowser,
    [switch]$Check,
    [ValidateRange(5, 600)][int]$TimeoutSeconds = 60
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$root = Split-Path -Parent $PSScriptRoot
$python = Join-Path $root '.venv\Scripts\python.exe'
$vite = Join-Path $root 'frontend\node_modules\vite\bin\vite.js'
$apiUrl = "http://127.0.0.1:$ApiPort"
$clientUrl = "http://127.0.0.1:$ClientPort/"

function Test-PortInUse([int]$Port) {
    $listening = $null
    try {
        $listening = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction Stop
    } catch {
        $listening = $null
    }
    if ($listening) { return $true }
    $listener = New-Object System.Net.Sockets.TcpListener([System.Net.IPAddress]::Loopback, $Port)
    try {
        $listener.Start()
        return $false
    } catch {
        return $true
    } finally {
        $listener.Stop()
    }
}

function Test-Answers([string]$Url) {
    try {
        $response = Invoke-WebRequest -Uri $Url -UseBasicParsing -TimeoutSec 2
        return $response.StatusCode -eq 200
    } catch {
        return $false
    }
}

# AST itself on the port of the frontend, with its API behind it. Another program is not opened.
function Test-AlreadyRunning {
    try {
        $page = Invoke-WebRequest -Uri $clientUrl -UseBasicParsing -TimeoutSec 5
        return $page.Content -match '<title>Adaptive Strength Tracker</title>' -and (Test-Answers "${clientUrl}api/v1/health")
    } catch {
        return $false
    }
}

function Stop-Server($Process, [string]$Name) {
    if ($null -eq $Process -or $Process.HasExited) { return }
    # The virtual environment's python.exe is a launcher with a child process, so stop the tree.
    & taskkill.exe /PID $Process.Id /T /F 2>&1 | Out-Null
    Write-Host "Stopped the $Name."
}

if (-not $Check -and (Test-PortInUse $ClientPort) -and (Test-AlreadyRunning)) {
    Write-Host "The tracker is already running at $clientUrl" -ForegroundColor Green
    if (-not $NoBrowser) { Start-Process $clientUrl }
    exit 0
}

$problems = @()
if (-not (Test-Path $python)) {
    $problems += "No virtual environment at .venv. Run the setup steps of docs\SETUP.md first."
}
if (-not (Test-Path $vite)) {
    $problems += "No frontend packages. Run: npm.cmd --prefix frontend ci"
}
$node = Get-Command node -ErrorAction SilentlyContinue
if ($null -eq $node) {
    $problems += "Node.js is not on PATH. Install Node.js and open a new PowerShell."
}
if ($ApiPort -eq $ClientPort) {
    $problems += "Choose different ports for the API and the frontend."
} else {
    if (Test-PortInUse $ApiPort) {
        $problems += "Port $ApiPort is in use. Stop the program that uses it, or choose -ApiPort."
    }
    if (Test-PortInUse $ClientPort) {
        $problems += "Port $ClientPort is in use. Stop the program that uses it, or choose -ClientPort."
    }
}
if ($problems.Count -eq 0) {
    # Read-only: the revision of the configured database against the newest migration. A SQLite
    # file that does not exist is reported before connecting, because connecting would create it.
    # Windows PowerShell 5.1 passes double quotes to native programs unescaped, so the code has none.
    $revisionCheck = @'
import sys
from pathlib import Path
from alembic.config import Config
from alembic.runtime.migration import MigrationContext
from alembic.script import ScriptDirectory
from ast_app.config import ROOT_DIR, Settings
from ast_app.database import database_url, make_engine
settings = Settings()
url = database_url(settings)
if url.get_backend_name() == 'sqlite' and url.database not in (None, '', ':memory:'):
    if not Path(url.database).is_file():
        print('missing ' + url.database)
        sys.exit(0)
head = ScriptDirectory.from_config(Config(str(ROOT_DIR / 'alembic.ini'))).get_current_head()
engine = make_engine(settings)
with engine.connect() as connection:
    current = MigrationContext.configure(connection).get_current_revision()
engine.dispose()
print((current or 'none') + ' ' + head)
'@
    # Native error output must not stop the script under ErrorActionPreference Stop.
    $ErrorActionPreference = 'Continue'
    $revisions = (& $python -c $revisionCheck 2>$null | Select-Object -Last 1)
    $ErrorActionPreference = 'Stop'
    if ($LASTEXITCODE -ne 0 -or -not $revisions) {
        $problems += "The database could not be read. Check AST_DATABASE_URL or .env."
    } elseif ($revisions.StartsWith('missing ')) {
        $missing = $revisions.Substring(8)
        $problems += "There is no database at $missing. Check AST_DATABASE_URL or .env, or create a new database with the setup steps of docs\SETUP.md."
    } else {
        $current, $head = $revisions -split ' '
        if ($current -ne $head) {
            $problems += "The database is at revision $current, but this version needs $head. Back up the database, then run: .\.venv\Scripts\python.exe -m alembic upgrade head"
        }
    }
}
if ($problems.Count -gt 0) {
    foreach ($problem in $problems) { Write-Host $problem -ForegroundColor Red }
    exit 1
}

# The variables below are set for the two servers only; the finally block restores this session's.
$savedProxyTarget = $env:VITE_API_PROXY_TARGET
$savedOrigins = $env:AST_FRONTEND_ORIGINS

$api = $null
$client = $null
$exitCode = 0
try {
    # The frontend sends API requests through its proxy. The API accepts the frontend's origin.
    $env:VITE_API_PROXY_TARGET = $apiUrl
    if ($ClientPort -ne 5173 -and -not $env:AST_FRONTEND_ORIGINS) {
        $env:AST_FRONTEND_ORIGINS = "[`"http://127.0.0.1:$ClientPort`",`"http://localhost:$ClientPort`"]"
    }
    Write-Host "Starting the API on $apiUrl and the frontend on $clientUrl ..."
    $api = Start-Process -FilePath $python -WorkingDirectory $root -NoNewWindow -PassThru -ArgumentList @(
        '-m', 'uvicorn', 'ast_app.main:app', '--host', '127.0.0.1', '--port', "$ApiPort"
    )
    $null = $api.Handle  # Keeps the exit code readable after the process ends.
    $client = Start-Process -FilePath $node.Source -WorkingDirectory (Join-Path $root 'frontend') -NoNewWindow -PassThru -ArgumentList @(
        "`"$vite`"", '--host', '127.0.0.1', '--port', "$ClientPort", '--strictPort'
    )
    $null = $client.Handle

    $deadline = (Get-Date).AddSeconds($TimeoutSeconds)
    $apiReady = $false
    $clientReady = $false
    while (-not ($apiReady -and $clientReady)) {
        if ($api.HasExited) { throw "The API stopped with exit code $($api.ExitCode). See its messages above." }
        if ($client.HasExited) { throw "The frontend stopped with exit code $($client.ExitCode). See its messages above." }
        if ((Get-Date) -gt $deadline) { throw "The servers did not answer within $TimeoutSeconds seconds." }
        if (-not $apiReady) { $apiReady = Test-Answers "$apiUrl/api/v1/health" }
        # Through the frontend's proxy, so the frontend is ready to talk to this API.
        if (-not $clientReady) { $clientReady = Test-Answers "${clientUrl}api/v1/health" }
        if (-not ($apiReady -and $clientReady)) { Start-Sleep -Milliseconds 500 }
    }
    Write-Host "The tracker is ready at $clientUrl" -ForegroundColor Green

    if ($Check) {
        Write-Host 'Check passed: both servers answered.'
    } else {
        if (-not $NoBrowser) { Start-Process $clientUrl }
        Write-Host 'Press Ctrl+C or close this window to stop both servers.'
        while (-not $api.HasExited -and -not $client.HasExited) { Start-Sleep -Seconds 1 }
        $stopped = if ($api.HasExited) { 'API' } else { 'frontend' }
        Write-Host "The $stopped stopped, so the other server stops too." -ForegroundColor Yellow
    }
} catch {
    Write-Host $_.Exception.Message -ForegroundColor Red
    $exitCode = 1
} finally {
    # Also runs after Ctrl+C. Closing the window ends every process of this console.
    Stop-Server $client 'frontend'
    Stop-Server $api 'API'
    # A null value removes the variable, as it was before the script.
    $env:VITE_API_PROXY_TARGET = $savedProxyTarget
    $env:AST_FRONTEND_ORIGINS = $savedOrigins
}
exit $exitCode
