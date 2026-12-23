param(
    [Parameter(Mandatory=$true)][ValidatePattern('^[a-z0-9][a-z0-9_-]*$')][string]$DockerId,
    [ValidatePattern('^[a-z0-9][a-z0-9_.-]{0,127}$')][string]$Tag='v1.0.0',
    [switch]$Publish
)
$ErrorActionPreference='Stop'
Set-Location $PSScriptRoot
$DockerId=$DockerId.ToLowerInvariant()
$front = "$DockerId/ontime-frontend:$Tag"
$back = "$DockerId/ontime-backend:$Tag"
$dest=Join-Path $PSScriptRoot 'hub-deploy'
New-Item -ItemType Directory -Force -Path $dest | Out-Null
$yaml=(Get-Content compose.yaml -Raw).Replace('build: ./frontend',"image: $front").Replace('build: ./backend',"image: $back").Replace('env_file: ./backend/.env','env_file: ./.env').Replace('ONTIME_WEB_PORT:-5173','ONTIME_HUB_WEB_PORT:-25173').Replace('ONTIME_API_PORT:-8000','ONTIME_HUB_API_PORT:-28000')
if ($yaml.Contains('build:') -or !$yaml.Contains("image: $front") -or !$yaml.Contains("image: $back")) {throw 'Check compose.yaml before release'}
$yaml=$yaml.Replace("    env_file: ./.env","").Replace('      MONGODB_URI:', '      GEMINI_API_KEY: ${GEMINI_API_KEY:?Set GEMINI_API_KEY in your private env file}' + [Environment]::NewLine + '      GEMINI_MODEL: ${GEMINI_MODEL:-gemini-3.1-flash-lite}' + [Environment]::NewLine + '      MONGODB_URI:')
$yaml | Set-Content hub-deploy/compose.yaml -Encoding ascii
@"
GEMINI_API_KEY=
GEMINI_MODEL=gemini-3.1-flash-lite
"@ | Set-Content hub-deploy/.env.example -Encoding ascii
'.env' | Set-Content hub-deploy/.gitignore -Encoding ascii
docker compose --env-file backend/.env -f hub-deploy/compose.yaml config --images
if ($LASTEXITCODE) { throw 'Compose validation failed' }
if (!$Publish) {Write-Output 'Preview only. Add -Publish to build and push both images.';return}
docker version --format '{{.Server.Version}}'
if ($LASTEXITCODE) {throw 'Docker Engine unavailable'}
foreach ($part in @('frontend','backend')) {
    docker build -t "$DockerId/ontime-${part}:$Tag" "./$part"
    if ($LASTEXITCODE) {throw "Build failed for $part"}
}
foreach ($image in @($front,$back)) {
    docker push $image
    if ($LASTEXITCODE) {throw "Push failed for $image. Verify docker login and the namespace."}
    Write-Output "https://hub.docker.com/r/$($image.Split(':')[0])"
}
Write-Output 'Push complete. Verify both tags are public and test hub-deploy/compose.yaml.'
