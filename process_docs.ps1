# Activate virtual environment if it exists
if (Test-Path "t2d-venv/Scripts/Activate.ps1") {
    . "t2d-venv/Scripts/Activate.ps1"
}

# Create necessary directories in backend if they don't exist
$backendDirs = @(
    "backend/docs4rag",
    "backend/logs",
    "backend/vector_store",
    "backend/document_index"
)

foreach ($dir in $backendDirs) {
    if (-not (Test-Path $dir)) {
        New-Item -ItemType Directory -Path $dir
        Write-Host "Created directory: $dir"
    }
}

# Run preprocess.py
Write-Host "Running document preprocessing..."
python backend/preprocess.py

# Check if the script executed successfully
if ($LASTEXITCODE -eq 0) {
    Write-Host "Document preprocessing completed successfully!"
} else {
    Write-Host "Error: Document preprocessing failed. Please check the logs in backend/logs directory."
} 