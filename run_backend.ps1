# Activate virtual environment if it exists
if (Test-Path "t2d-venv-3.12\Scripts\Activate.ps1") {
    Write-Host "Activating virtual environment..."
    .\t2d-venv-3.12\Scripts\Activate.ps1
} else {
    Write-Host "Virtual environment not found. Creating one..."
    python -m venv t2d-venv-3.12
    .\t2d-venv-3.12\Scripts\Activate.ps1
}

# Set Python path to include backend directory
$backendDir = Join-Path (Get-Location) "backend"
$env:PYTHONPATH = $backendDir

# Initialize conda if available, install if not present
Write-Host "Checking for conda installation..."
$condaPath = "$env:USERPROFILE\miniconda3\Scripts\conda.exe"

if (-not (Test-Path $condaPath)) {
    Write-Host "Conda not found. Installing Miniconda..."
    
    # Create temp directory for download
    $tempDir = "$env:TEMP\miniconda_install"
    if (-not (Test-Path $tempDir)) {
        New-Item -ItemType Directory -Path $tempDir -Force | Out-Null
    }
    
    # Download Miniconda installer
    $minicondaUrl = "https://repo.anaconda.com/miniconda/Miniconda3-latest-Windows-x86_64.exe"
    $installerPath = "$tempDir\Miniconda3-latest-Windows-x86_64.exe"
    
    Write-Host "Downloading Miniconda installer..."
    try {
        Invoke-WebRequest -Uri $minicondaUrl -OutFile $installerPath -UseBasicParsing
        Write-Host "Download completed successfully."
    } catch {
        Write-Host "Error downloading Miniconda: $_"
        Write-Host "Please download Miniconda manually from https://docs.conda.io/en/latest/miniconda.html"
        exit 1
    }
    
    # Install Miniconda silently
    Write-Host "Installing Miniconda (this may take a few minutes)..."
    try {
        Start-Process -FilePath $installerPath -ArgumentList "/S", "/D=$env:USERPROFILE\miniconda3" -Wait
        Write-Host "Miniconda installation completed."
    } catch {
        Write-Host "Error installing Miniconda: $_"
        exit 1
    }
    
    # Clean up installer
    Remove-Item $installerPath -Force -ErrorAction SilentlyContinue
    Remove-Item $tempDir -Force -ErrorAction SilentlyContinue
    
    # Update conda path after installation
    $condaPath = "$env:USERPROFILE\miniconda3\Scripts\conda.exe"
    
    # Verify installation
    if (-not (Test-Path $condaPath)) {
        Write-Host "Miniconda installation verification failed. Please install manually."
        exit 1
    }
}

# Initialize conda for current session
Write-Host "Initializing conda..."
try {
    # Initialize conda for current session
    & $condaPath init powershell | Out-Null
    
    # Source the conda hook
    $condaHookPath = "$env:USERPROFILE\miniconda3\shell\condabin\conda-hook.ps1"
    if (Test-Path $condaHookPath) {
        . $condaHookPath
    }
    
    # Refresh environment variables
    $env:PATH = [System.Environment]::GetEnvironmentVariable("PATH", "Machine") + ";" + [System.Environment]::GetEnvironmentVariable("PATH", "User")
    
    Write-Host "Conda initialized successfully."
} catch {
    Write-Host "Error initializing conda: $_"
    exit 1
}

# Check if conda is available
$condaAvailable = Test-Path $condaPath

# Install faiss-cpu using the best available method
Write-Host "Installing faiss-cpu..."
if ($condaAvailable) {
    # Try conda first
    try {
        $faissCheck = conda list faiss-cpu | Select-String -Pattern "faiss-cpu"
        if (-not $faissCheck) {
            Write-Host "Installing faiss-cpu via conda..."
            conda install -c conda-forge faiss-cpu -y
        } else {
            Write-Host "faiss-cpu is already installed via conda."
        }
    } catch {
        Write-Host "Conda installation failed. Trying pip..."
        pip install faiss-cpu
    }
} else {
    Write-Host "faiss-cpu is already installed."
}

# Install requirements in the virtual environment
Write-Host "Installing requirements in virtual environment..."
$venvPython = ".\t2d-venv-3.12\Scripts\python.exe"

# Upgrade pip first
& $venvPython -m pip install --upgrade pip

# Install requirements using the virtual environment's Python
& $venvPython -m pip install -r backend/requirements.txt

# Create necessary directories
Write-Host "Creating necessary directories..."
$directories = @(
    "backend\logs",
    "backend\docs4rag",
    "backend\document_index",
    "backend\vector_store",
    "backend\uploadedcontent",
    "backend\assets\files",
    "backend\assets\images"
)

foreach ($dir in $directories) {
    if (-not (Test-Path $dir)) {
        New-Item -ItemType Directory -Path $dir -Force
        Write-Host "Created directory: $dir"
    }
}

# Check if port 8000 is already in use
$portInUse = Get-NetTCPConnection -LocalPort 8000 -ErrorAction SilentlyContinue
if ($portInUse) {
    Write-Host "Port 8000 is already in use. Please free up the port and try again."
    exit 1
}

# Start the server
Write-Host "Starting backend server..."
try {
    # Change to backend directory and run uvicorn from there
    Push-Location $backendDir
    
    # Use the virtual environment's Python to run uvicorn (use relative path from backend)
    $venvPythonRelative = "..\t2d-venv-3.12\Scripts\python.exe"
    
    # Run uvicorn with proper arguments
    Write-Host "Running: $venvPythonRelative -m uvicorn main:app --reload --host 0.0.0.0 --port 8000"
    & $venvPythonRelative -m uvicorn main:app --reload --host 0.0.0.0 --port 8000
} catch {
    Write-Host "Error starting server: $_"
    Pop-Location
    exit 1
} finally {
    Pop-Location
}