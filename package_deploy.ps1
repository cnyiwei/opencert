
$projectPath = "e:\project\opencert"
$zipPath = "e:\project\opencert\opencert_deploy.zip"

# Remove existing zip if it exists
if (Test-Path $zipPath) {
    Remove-Item $zipPath
}

# Define files and folders to include
$include = @(
    "certificates",
    "core",
    "opencert",
    "static",
    "templates",
    "manage.py",
    "requirements.txt",
    "Dockerfile",
    "docker-compose.yml",
    ".dockerignore",
    "download_assets.py",
    "README.md"
)

# Create a temporary directory for staging
$tempDir = Join-Path $projectPath "temp_deploy"
if (Test-Path $tempDir) {
    Remove-Item $tempDir -Recurse -Force
}
New-Item -ItemType Directory -Path $tempDir | Out-Null

# Copy items to temp dir
foreach ($item in $include) {
    $source = Join-Path $projectPath $item
    $destination = Join-Path $tempDir $item
    if (Test-Path $source) {
        Copy-Item -Path $source -Destination $destination -Recurse -Container
    } else {
        Write-Host "Warning: $item not found."
    }
}

# Create media folder (empty)
New-Item -ItemType Directory -Path (Join-Path $tempDir "media") | Out-Null

# Create zip
Compress-Archive -Path "$tempDir\*" -DestinationPath $zipPath

# Cleanup
Remove-Item $tempDir -Recurse -Force

Write-Host "Deployment package created at $zipPath"
