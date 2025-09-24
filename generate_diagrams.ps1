# Talk2Data ZeroETL - Diagram Generation Script
# This script generates all architecture diagrams using Mermaid CLI

Write-Host "=== Talk2Data ZeroETL Diagram Generation ===" -ForegroundColor Green
Write-Host ""

# Check if Mermaid CLI is installed
Write-Host "Checking Mermaid CLI installation..." -ForegroundColor Yellow
try {
    $version = mmdc --version
    Write-Host "Mermaid CLI version: $version" -ForegroundColor Green
} catch {
    Write-Host "Mermaid CLI not found. Installing..." -ForegroundColor Red
    npm install -g @mermaid-js/mermaid-cli
    if ($LASTEXITCODE -ne 0) {
        Write-Host "Failed to install Mermaid CLI. Please install manually." -ForegroundColor Red
        exit 1
    }
}

Write-Host ""
Write-Host "Generating architecture diagrams..." -ForegroundColor Yellow

# Generate System Overview Diagram
Write-Host "1. Generating System Overview Diagram..." -ForegroundColor Cyan
mmdc -i Talk2Data_System_Overview.mmd -o Talk2Data_System_Overview.png -t dark -b transparent
if ($LASTEXITCODE -eq 0) {
    Write-Host "   ✓ System Overview diagram generated" -ForegroundColor Green
} else {
    Write-Host "   ✗ Failed to generate System Overview diagram" -ForegroundColor Red
}

# Generate ZeroETL Pipeline Diagram
Write-Host "2. Generating ZeroETL Pipeline Diagram..." -ForegroundColor Cyan
mmdc -i Talk2Data_ZeroETL_Pipeline.mmd -o Talk2Data_ZeroETL_Pipeline.png -t dark -b transparent
if ($LASTEXITCODE -eq 0) {
    Write-Host "   ✓ ZeroETL Pipeline diagram generated" -ForegroundColor Green
} else {
    Write-Host "   ✗ Failed to generate ZeroETL Pipeline diagram" -ForegroundColor Red
}

# Generate Data Flow Diagram
Write-Host "3. Generating Data Flow Diagram..." -ForegroundColor Cyan
mmdc -i Talk2Data_Data_Flow.mmd -o Talk2Data_Data_Flow.png -t dark -b transparent
if ($LASTEXITCODE -eq 0) {
    Write-Host "   ✓ Data Flow diagram generated" -ForegroundColor Green
} else {
    Write-Host "   ✗ Failed to generate Data Flow diagram" -ForegroundColor Red
}

# Generate Technology Stack Diagram
Write-Host "4. Generating Technology Stack Diagram..." -ForegroundColor Cyan
mmdc -i Talk2Data_Technology_Stack.mmd -o Talk2Data_Technology_Stack.png -t dark -b transparent
if ($LASTEXITCODE -eq 0) {
    Write-Host "   ✓ Technology Stack diagram generated" -ForegroundColor Green
} else {
    Write-Host "   ✗ Failed to generate Technology Stack diagram" -ForegroundColor Red
}

# Generate Deployment Architecture Diagram
Write-Host "5. Generating Deployment Architecture Diagram..." -ForegroundColor Cyan
mmdc -i Talk2Data_Deployment_Architecture.mmd -o Talk2Data_Deployment_Architecture.png -t dark -b transparent
if ($LASTEXITCODE -eq 0) {
    Write-Host "   ✓ Deployment Architecture diagram generated" -ForegroundColor Green
} else {
    Write-Host "   ✗ Failed to generate Deployment Architecture diagram" -ForegroundColor Red
}

Write-Host ""
Write-Host "=== Diagram Generation Complete ===" -ForegroundColor Green
Write-Host ""

# List generated files
Write-Host "Generated diagram files:" -ForegroundColor Yellow
Get-ChildItem -Name "*.png" | ForEach-Object {
    $size = (Get-Item $_).Length
    $sizeKB = [math]::Round($size / 1KB, 2)
    Write-Host "  - $_ ($sizeKB KB)" -ForegroundColor White
}

Write-Host ""
Write-Host "To view diagrams:" -ForegroundColor Yellow
Write-Host "  - Open PNG files with any image viewer" -ForegroundColor White
Write-Host "  - Edit source files (.mmd) with any text editor" -ForegroundColor White
Write-Host "  - Use Mermaid Live Editor: https://mermaid.live/" -ForegroundColor White

Write-Host ""
Write-Host "To regenerate diagrams:" -ForegroundColor Yellow
Write-Host "  - Run this script again: .\generate_diagrams.ps1" -ForegroundColor White
Write-Host "  - Or run individual mmdc commands" -ForegroundColor White