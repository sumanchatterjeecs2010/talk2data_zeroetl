# Test Backend Script
# This script helps ensure proper testing workflow with delays

param(
    [string]$TestType = "basic",
    [int]$WaitTime = 60
)

Write-Host "=========================================="
Write-Host "  Talk2Data Backend Testing Helper"
Write-Host "=========================================="
Write-Host ""

# Check if backend is running
Write-Host "Checking if backend server is running..."
try {
    $response = Invoke-WebRequest -Uri "http://localhost:8000" -TimeoutSec 5 -ErrorAction Stop
    Write-Host "✅ Backend server is running and responding"
} catch {
    Write-Host "❌ Backend server is not responding"
    Write-Host "Please start the backend server first using: .\run_backend.ps1"
    exit 1
}

# Wait for server to be fully ready
Write-Host ""
Write-Host "⏳ Waiting $WaitTime seconds to ensure server is fully restarted and ready..."
Write-Host "   (This prevents testing during server restart/initialization)"
Write-Host ""

for ($i = $WaitTime; $i -gt 0; $i--) {
    Write-Progress -Activity "Waiting for server to be ready" -Status "Time remaining: $i seconds" -PercentComplete (($WaitTime - $i) / $WaitTime * 100)
    Start-Sleep -Seconds 1
}
Write-Progress -Activity "Waiting for server to be ready" -Completed

Write-Host ""
Write-Host "🚀 Starting backend tests..."

# Basic health check
Write-Host ""
Write-Host "1. Testing basic health endpoint..."
try {
    $healthResponse = Invoke-WebRequest -Uri "http://localhost:8000" -TimeoutSec 10
    if ($healthResponse.StatusCode -eq 200) {
        Write-Host "   ✅ Health check passed"
    } else {
        Write-Host "   ❌ Health check failed with status: $($healthResponse.StatusCode)"
    }
} catch {
    Write-Host "   ❌ Health check failed: $($_.Exception.Message)"
}

# Test models endpoint
Write-Host ""
Write-Host "2. Testing models endpoint..."
try {
    $modelsResponse = Invoke-WebRequest -Uri "http://localhost:8000/api/models" -TimeoutSec 10
    if ($modelsResponse.StatusCode -eq 200) {
        $modelsData = $modelsResponse.Content | ConvertFrom-Json
        Write-Host "   ✅ Models endpoint working"
        Write-Host "   📋 Available providers: $($modelsData.PSObject.Properties.Name -join ', ')"
    } else {
        Write-Host "   ❌ Models endpoint failed with status: $($modelsResponse.StatusCode)"
    }
} catch {
    Write-Host "   ❌ Models endpoint failed: $($_.Exception.Message)"
}

# Test DuckDB catalog endpoint
Write-Host ""
Write-Host "3. Testing DuckDB catalog endpoint..."
try {
    $catalogResponse = Invoke-WebRequest -Uri "http://localhost:8000/api/duckdb-catalog" -TimeoutSec 10
    if ($catalogResponse.StatusCode -eq 200) {
        $catalogData = $catalogResponse.Content | ConvertFrom-Json
        Write-Host "   ✅ DuckDB catalog endpoint working"
        Write-Host "   📊 Schemas: $($catalogData.schemas), Views: $($catalogData.views), Tables: $($catalogData.tables)"
    } else {
        Write-Host "   ❌ DuckDB catalog endpoint failed with status: $($catalogResponse.StatusCode)"
    }
} catch {
    Write-Host "   ❌ DuckDB catalog endpoint failed: $($_.Exception.Message)"
}

# Test structured data upload endpoint (without actually uploading)
Write-Host ""
Write-Host "4. Testing structured upload endpoint availability..."
try {
    $uploadResponse = Invoke-WebRequest -Uri "http://localhost:8000/api/upload-structured" -Method POST -TimeoutSec 5 -ErrorAction Stop
} catch {
    if ($_.Exception.Response.StatusCode -eq 422) {
        Write-Host "   ✅ Structured upload endpoint is available (422 expected for missing data)"
    } elseif ($_.Exception.Response.StatusCode -eq 401) {
        Write-Host "   ✅ Structured upload endpoint is available (401 expected for missing user ID)"
    } else {
        Write-Host "   ❌ Structured upload endpoint failed: $($_.Exception.Message)"
    }
}

Write-Host ""
Write-Host "=========================================="
Write-Host "  Backend Testing Complete"
Write-Host "=========================================="
Write-Host ""
Write-Host "💡 Development Tips:"
Write-Host "   • When making multiple Python file changes, wait 60+ seconds before testing"
Write-Host "   • The server batches file changes with a 2-second delay"
Write-Host "   • Only .py files in the backend directory trigger restarts"
Write-Host "   • Use this script after making changes: .\test_backend.ps1"
Write-Host ""
Write-Host "Frontend: http://localhost:5173"
Write-Host "Backend:  http://localhost:8000"
Write-Host "API Docs: http://localhost:8000/docs"
