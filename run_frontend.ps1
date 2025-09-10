# Check if Node.js is installed and add to PATH if needed
$nodejsPath = "C:\Program Files\nodejs"
if (-not (Get-Command node -ErrorAction SilentlyContinue)) {
    # Try to add Node.js to PATH if it exists at the default location
    if (Test-Path $nodejsPath) {
        Write-Host "Node.js found at $nodejsPath. Adding to PATH..."
        $env:PATH = "$nodejsPath;$env:PATH"
        
        # Verify node is now accessible
        if (-not (Get-Command node -ErrorAction SilentlyContinue)) {
            Write-Host "Failed to add Node.js to PATH. Please ensure Node.js is properly installed."
            exit 1
        }
    } else {
        Write-Host "Node.js is not installed or not found at expected location. Please install Node.js and try again."
        exit 1
    }
}

# Check Node.js version
$nodeVersion = node --version
Write-Host "Node.js version: $nodeVersion"

# Check if npm is installed (should be available if node is working)
if (-not (Get-Command npm -ErrorAction SilentlyContinue)) {
    Write-Host "npm is not available. Please ensure Node.js is properly installed with npm."
    exit 1
}

# Check npm version
$npmVersion = npm --version
Write-Host "npm version: $npmVersion"

# Change to the frontend directory
Write-Host "Changing to frontend directory..."
Set-Location frontend

# Check if package.json exists
if (-not (Test-Path "package.json")) {
    Write-Host "package.json not found in frontend directory. Please ensure you're in the correct directory."
    exit 1
}

# Display package.json contents
Write-Host "Checking package.json contents..."
Get-Content package.json | Write-Host

# Check if vite.config.js exists
if (-not (Test-Path "vite.config.js")) {
    Write-Host "vite.config.js not found. Creating default configuration..."
    # Create default vite.config.js if it doesn't exist
    @"
import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    host: true,
    open: true
  }
})
"@ | Out-File -FilePath "vite.config.js" -Encoding UTF8
}

# Check if src directory exists
if (-not (Test-Path "src")) {
    Write-Host "src directory not found. Please ensure you're in the correct directory."
    exit 1
}

# Check if main.jsx exists
if (-not (Test-Path "src/main.jsx")) {
    Write-Host "src/main.jsx not found. Please ensure you're in the correct directory."
    exit 1
}

# Install dependencies if node_modules doesn't exist
if (-not (Test-Path "node_modules")) {
    Write-Host "Installing dependencies..."
    npm install
} else {
    Write-Host "node_modules already exists. Skipping installation."
}

# Check if port 5173 is already in use
$portInUse = Get-NetTCPConnection -LocalPort 5173 -ErrorAction SilentlyContinue
if ($portInUse) {
    Write-Host "Port 5173 is already in use. Please free up the port and try again."
    Write-Host "Process using port 5173:"
    Get-Process -Id $portInUse.OwningProcess | Select-Object Id, ProcessName, Path
    exit 1
}

# Start the development server
Write-Host "Starting frontend development server..."
try {
    # Clear npm cache first
    Write-Host "Clearing npm cache..."
    npm cache clean --force
    
    # Start the development server with verbose output
    Write-Host "Running npm run dev..."
    npm run dev
} catch {
    Write-Host "Error starting frontend server: $_"
    Write-Host "Stack trace:"
    Write-Host $_.ScriptStackTrace
    exit 1
}
