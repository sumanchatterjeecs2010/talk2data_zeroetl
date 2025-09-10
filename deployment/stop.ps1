# PowerShell Script to Stop Talk2Data Application in Docker Desktop

Write-Host "--- Stopping Talk2Data Application ---" -ForegroundColor Cyan

# Check if Docker is running
if (-not (Get-Command docker -ErrorAction SilentlyContinue)) {
    Write-Host "ERROR: Docker command not found. Is Docker Desktop running and in PATH?" -ForegroundColor Red
    exit 1
}
Write-Host "[+] Docker found."

# Check if Docker Compose v2 is available
try {
    docker compose version | Out-Null
    Write-Host "[+] Docker Compose command found."
}
catch {
    Write-Host "ERROR: Docker Compose command failed. Check Docker Desktop installation." -ForegroundColor Red
    exit 1
}

# Check if docker-compose.yml exists in the current directory
if (-not (Test-Path ".\docker-compose.yml")) {
    Write-Host "ERROR: docker-compose.yml not found in current directory ($(Get-Location))." -ForegroundColor Red
    exit 1
}
Write-Host "[+] docker-compose.yml found."

# Get the directory where the script is located
$scriptDir = Split-Path -Path $MyInvocation.MyCommand.Definition -Parent

# Change to the script's directory
Push-Location $scriptDir

Write-Host "Stopping Talk2Data application and telemetry stack..."

# Run docker-compose down
docker-compose down --volumes --remove-orphans # Remove volumes and orphans for a clean stop

if ($LASTEXITCODE -ne 0) {
    Write-Error "Docker Compose failed to stop services cleanly."
} else {
    Write-Host "Talk2Data services stopped and resources potentially removed."
}

# Return to the original directory
Pop-Location

Write-Host "--- Stop Process Complete ---" -ForegroundColor Cyan 