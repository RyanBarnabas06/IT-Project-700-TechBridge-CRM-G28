param(
    [string]$PythonExecutable = '.\.venv\Scripts\python.exe'
)

$ErrorActionPreference = 'Stop'
$sourceRoot = $PSScriptRoot
$previousSqliteMode = $env:USE_SQLITE

if ($env:OS -ne 'Windows_NT') {
    throw 'Build the Windows application on Windows x64.'
}

Push-Location -LiteralPath $sourceRoot
try {
    & $PythonExecutable -c "import struct, sys; assert sys.version_info[:2] == (3, 12) and struct.calcsize('P') == 8, 'Python 3.12 x64 is required.'"
    if ($LASTEXITCODE -ne 0) { throw 'The Python environment check failed.' }

    $env:USE_SQLITE = '1'
    & $PythonExecutable manage.py check
    if ($LASTEXITCODE -ne 0) { throw 'Django checks failed.' }

    & $PythonExecutable manage.py collectstatic --noinput
    if ($LASTEXITCODE -ne 0) { throw 'Local static file collection failed.' }

    $buildArguments = @(
        '--noconfirm'
        '--clean'
        '--onefile'
        '--windowed'
        '--name', 'TechBridgeCRM'
        '--paths', $sourceRoot
        '--collect-all', 'django'
        '--collect-submodules', 'crm'
        '--collect-submodules', 'config'
        '--collect-submodules', 'whitenoise'
        '--collect-data', 'tzdata'
        '--hidden-import', 'waitress'
        '--hidden-import', 'regional_data'
        '--add-data', ((Join-Path $sourceRoot 'templates') + ';templates')
        '--add-data', ((Join-Path $sourceRoot 'staticfiles') + ';staticfiles')
        '--add-data', ((Join-Path $sourceRoot 'static') + ';static')
        (Join-Path $sourceRoot 'launch_crm.py')
    )
    & $PythonExecutable -m PyInstaller @buildArguments
    if ($LASTEXITCODE -ne 0) { throw 'The one-file Windows build failed.' }

    Write-Host ('Application created: ' + (Join-Path $sourceRoot 'dist\TechBridgeCRM.exe'))
}
finally {
    $env:USE_SQLITE = $previousSqliteMode
    Pop-Location
}
