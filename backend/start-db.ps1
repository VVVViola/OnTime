$ErrorActionPreference = "Stop"
$root = Split-Path $PSScriptRoot -Parent
$exe = Join-Path $root ".venv\mongodb-win32-x86_64-windows-8.0.16\bin\mongod.exe"
if (!(Test-Path $exe)) { $exe = (Get-Command mongod).Source }
$data = Join-Path $root ".local-mongo"
New-Item -ItemType Directory -Path $data -Force | Out-Null
& $exe --dbpath $data --bind_ip 127.0.0.1 --port 27017 --logpath "$data\mongod.log" --logappend
