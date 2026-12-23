param(
    [switch]$SkipBuild,
    [ValidatePattern('^[0-9a-f]{32}$')][string]$RecordId
)
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
$previousWeb = $env:ONTIME_WEB_PORT
$previousApi = $env:ONTIME_API_PORT
try {
$env:ONTIME_WEB_PORT = '15173'
$env:ONTIME_API_PORT = '18000'
$base = 'http://127.0.0.1:15173'
docker version --format '{{.Server.Version}}'
if ($LASTEXITCODE -ne 0) { throw 'Start Docker Desktop and check Docker engine access.' }
if (!$SkipBuild -and !$RecordId) {
    docker compose -p ontimecheck up --build -d
    if ($LASTEXITCODE -ne 0) { throw 'Container build or startup failed.' }
}
docker compose -p ontimecheck ps
$ready = $false
for ($i=0; $i -lt 45; $i++) {
    try {
        $ready = (Invoke-RestMethod "$base/api/health" -TimeoutSec 4).status -eq 'ok'
        if ($ready) { break }
    } catch {}
    Start-Sleep -Seconds 2
}
if (!$ready) { throw 'API unavailable. Run docker compose -p ontimecheck logs --tail 50' }
if ((Invoke-WebRequest $base -UseBasicParsing).Content -notmatch 'OnTime') { throw 'Missing frontend' }
Write-Output "Frontend and API ready at $base"
$order = Get-Content backend/sample_request.json -Raw | ConvertFrom-Json
$order.Road_Distance_km = 8.5
$prediction = Invoke-RestMethod "$base/api/predict" -Method Post -ContentType application/json -Body ($order | ConvertTo-Json)
if ($RecordId) {
    $read = "const r=db.analyses.findOne({_id:'$RecordId'}); if(!r || r.request.order.Road_Distance_km!==8.5) quit(1); print(JSON.stringify(r.response))"
    $stored = docker compose -p ontimecheck exec -T mongo mongosh delivery --quiet --eval $read
    if ($LASTEXITCODE -ne 0) { throw 'Cannot read this test record from MongoDB.' }
    $a = $stored | ConvertFrom-Json
    if ($a.record_id -ne $RecordId) { throw 'Record ID mismatch.' }
} else {
$payload = @{order=$order;question='How long will my delivery take and how can I report a missing dish?'} | ConvertTo-Json -Depth 5
try {
$a = Invoke-RestMethod "$base/api/agent" -Method Post -ContentType application/json -Body $payload -TimeoutSec 250
} catch {
    Write-Warning "Agent request failed. The frontend and prediction endpoint responded. Retry with .\verify-docker.ps1 -SkipBuild"
    throw
}
}
if ($a.record_id -notmatch '^[a-f0-9]{32}$' -or $a.intent -ne 'combined' -or !$a.support.citations.Count -or $prediction.predicted_total_minutes -ne $a.prediction.predicted_total_minutes) { throw 'Unexpected agent result' }
$check = "const r=db.analyses.findOne({_id:'$($a.record_id)'}); if(!r || r.request.order.Road_Distance_km!==8.5 || r.response.record_id!==r._id) quit(1); print(r._id)"
docker compose -p ontimecheck exec -T mongo mongosh delivery --quiet --eval $check
if ($LASTEXITCODE -ne 0) { throw 'MongoDB readback failed.' }
Write-Output $a.answer
if ($RecordId) {
    Write-Output 'PASS: live frontend and prediction matched a previously saved agent result with citations.'
} else {
    Write-Output 'PASS: frontend, API, prediction, cited response and MongoDB readback'
}

} finally {
    $env:ONTIME_WEB_PORT = $previousWeb
    $env:ONTIME_API_PORT = $previousApi
}
