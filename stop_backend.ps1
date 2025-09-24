# Stop Backend Services Script
# This script stops all services running on port 8000

Write-Host "Checking for services on port 8000..."

# Get all processes using port 8000
$processesOnPort8000 = Get-NetTCPConnection -LocalPort 8000 -ErrorAction SilentlyContinue

if ($processesOnPort8000) {
    Write-Host "Found the following processes using port 8000:"
    $processesOnPort8000 | ForEach-Object {
        $process = Get-Process -Id $_.OwningProcess -ErrorAction SilentlyContinue
        if ($process) {
            Write-Host "  - Process ID: $($_.OwningProcess), Name: $($process.ProcessName)"
        }
    }
    
    Write-Host "Stopping processes..."
    
    # Stop each process
    $processesOnPort8000 | ForEach-Object {
        try {
            Stop-Process -Id $_.OwningProcess -Force
            Write-Host "  ✓ Stopped process ID: $($_.OwningProcess)"
        } catch {
            Write-Host "  ✗ Failed to stop process ID: $($_.OwningProcess) - $($_.Exception.Message)"
        }
    }
    
    # Wait a moment and verify
    Start-Sleep -Seconds 2
    
    # Check if port is now free
    $remainingProcesses = Get-NetTCPConnection -LocalPort 8000 -ErrorAction SilentlyContinue
    if ($remainingProcesses) {
        Write-Host "⚠️  Some processes may still be running on port 8000"
    } else {
        Write-Host "✅ Port 8000 is now free"
    }
} else {
    Write-Host "✅ No services found running on port 8000"
}

# Also check for any Python/uvicorn processes that might be related
Write-Host "`nChecking for related backend processes..."
$backendProcesses = Get-Process | Where-Object {
    $_.ProcessName -like "*python*" -or 
    $_.ProcessName -like "*uvicorn*" -or 
    $_.ProcessName -like "*fastapi*"
} | Where-Object {
    $_.CommandLine -like "*main:app*" -or 
    $_.CommandLine -like "*uvicorn*" -or
    $_.CommandLine -like "*8000*"
}

if ($backendProcesses) {
    Write-Host "Found related backend processes:"
    $backendProcesses | ForEach-Object {
        Write-Host "  - Process ID: $($_.Id), Name: $($_.ProcessName)"
    }
    
    $backendProcesses | ForEach-Object {
        try {
            Stop-Process -Id $_.Id -Force
            Write-Host "  ✓ Stopped backend process ID: $($_.Id)"
        } catch {
            Write-Host "  ✗ Failed to stop backend process ID: $($_.Id) - $($_.Exception.Message)"
        }
    }
} else {
    Write-Host "✅ No related backend processes found"
}

Write-Host "`nBackend services stopped successfully!"

