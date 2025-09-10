# PowerShell Script to Start Talk2Data Application in Docker Desktop

# Get the directory where the script is located
$scriptDir = Split-Path -Path $MyInvocation.MyCommand.Definition -Parent

# Change to the script's directory to ensure docker-compose finds the files
Push-Location $scriptDir

Write-Host "Starting Talk2Data application and telemetry stack using Docker Compose..."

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

# Run docker-compose up in detached mode
docker-compose up -d --build # Add --build to ensure images are rebuilt if Dockerfiles change

if ($LASTEXITCODE -ne 0) {
    Write-Error "Docker Compose failed to start."
} else {
    Write-Host "Talk2Data services should be starting."
    Write-Host "Access Frontend (via Nginx): http://localhost:8888"
    Write-Host "Access Grafana: http://localhost:3000"
    Write-Host "Access Backend API directly: http://localhost:8000"

    # Check and pull Ollama model if necessary
    Write-Host "Checking Ollama model (gemma3:4b) in talk2data-backend..." -ForegroundColor Cyan
    $modelCheck = docker compose exec talk2data-backend ollama list 2>&1 | Select-String -Pattern "gemma3:4b"
    if (-not $modelCheck) {
        Write-Host "Model gemma3:4b not found in talk2data-backend. Pulling..." -ForegroundColor Yellow
        docker compose exec talk2data-backend ollama pull gemma3:4b
        if ($LASTEXITCODE -eq 0) {
            Write-Host "Model gemma3:4b pulled successfully." -ForegroundColor Green
        } else {
            Write-Host "Error pulling Ollama model. Check 'talk2data-backend' logs." -ForegroundColor Red
        }
    } else {
        Write-Host "Model gemma3:4b already exists in talk2data-backend." -ForegroundColor Green
    }

    Write-Host "Application should be accessible shortly at http://localhost:80" -ForegroundColor Green
}

# Return to the original directory
Pop-Location

Write-Host "--- Startup Process Complete ---" -ForegroundColor Cyan 