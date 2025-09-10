# PowerShell script to run the enhanced multi-model preprocessor

# Command-line arguments
param (
    [string]$docsDir,
    [string]$vectorStore,
    [switch]$forceRecreate
)

# Activate virtual environment if it exists
if (Test-Path "t2d-venv-3.11\Scripts\Activate.ps1") {
    Write-Host "Activating virtual environment..."
    .\t2d-venv-3.11\Scripts\Activate.ps1
} else {
    Write-Host "Virtual environment not found. Creating one..."
    python -m venv t2d-venv-3.11
    .\t2d-venv-3.11\Scripts\Activate.ps1
}

# Set Python path to include both backend and project root
$backendDir = Get-Location
$projectRoot = $backendDir.Parent
$env:PYTHONPATH = "$projectRoot;$backendDir"

# Set environment variable to use multi-model embeddings
$env:USE_MULTI_MODEL_EMBEDDINGS = "true"

# Suppress pdfminer warnings
$env:PYTHONWARNINGS = "ignore::UserWarning:pdfminer.*"

# Set default paths if not provided
if (-not $docsDir) {
    $docsDir = ".\backend\docs4rag"
    Write-Host "Using default docs directory: $docsDir" -ForegroundColor Yellow
}

if (-not $vectorStore) {
    $vectorStore = ".\backend\vector_store"
    Write-Host "Using default vector store path: $vectorStore" -ForegroundColor Yellow
}

# Build the command
$command = "python .\backend\preprocessv2.py"

# Add parameters
$command += " --docs-dir `"$docsDir`""
$command += " --vector-store `"$vectorStore`""

if ($forceRecreate) {
    $command += " --force-recreate"
}

# Display the command being run
Write-Host "Running command: $command" -ForegroundColor Cyan

# Run the command
Invoke-Expression $command 