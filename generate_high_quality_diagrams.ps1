# Talk2Data ZeroETL - High Quality Diagram Generation Script

Write-Host "=== Talk2Data ZeroETL High Quality Diagram Generation ===" -ForegroundColor Green
Write-Host ""

# Check if Mermaid CLI is installed
Write-Host "Checking Mermaid CLI..." -ForegroundColor Yellow
mmdc --version
if ($LASTEXITCODE -ne 0) {
    Write-Host "Installing Mermaid CLI..." -ForegroundColor Red
    npm install -g @mermaid-js/mermaid-cli
}

Write-Host ""
Write-Host "Generating HIGH QUALITY diagrams with improved resolution..." -ForegroundColor Yellow
Write-Host ""

# Generate detailed diagrams with high resolution
Write-Host "1. System Overview (High Resolution)..." -ForegroundColor Cyan
mmdc -i Talk2Data_System_Overview.mmd -o Talk2Data_System_Overview.png -t dark -b white -w 1600 -H 1200 -s 2

Write-Host "2. ZeroETL Pipeline (High Resolution)..." -ForegroundColor Cyan
mmdc -i Talk2Data_ZeroETL_Pipeline.mmd -o Talk2Data_ZeroETL_Pipeline.png -t dark -b white -w 1600 -H 1200 -s 2

Write-Host "3. Data Flow (High Resolution)..." -ForegroundColor Cyan
mmdc -i Talk2Data_Data_Flow.mmd -o Talk2Data_Data_Flow.png -t dark -b white -w 1600 -H 1200 -s 2

Write-Host "4. Technology Stack (High Resolution)..." -ForegroundColor Cyan
mmdc -i Talk2Data_Technology_Stack.mmd -o Talk2Data_Technology_Stack.png -t dark -b white -w 1600 -H 1200 -s 2

Write-Host "5. Deployment Architecture (High Resolution)..." -ForegroundColor Cyan
mmdc -i Talk2Data_Deployment_Architecture.mmd -o Talk2Data_Deployment_Architecture.png -t dark -b white -w 1600 -H 1200 -s 2

Write-Host ""
Write-Host "Generating SIMPLIFIED diagrams for better readability..." -ForegroundColor Yellow
Write-Host ""

# Generate simplified diagrams
Write-Host "6. System Overview (Simplified)..." -ForegroundColor Cyan
mmdc -i Talk2Data_System_Overview_Simple.mmd -o Talk2Data_System_Overview_Simple.png -t dark -b white -w 1400 -H 1000 -s 2

Write-Host "7. ZeroETL Pipeline (Simplified)..." -ForegroundColor Cyan
mmdc -i Talk2Data_ZeroETL_Simple.mmd -o Talk2Data_ZeroETL_Simple.png -t dark -b white -w 1400 -H 1000 -s 2

Write-Host "8. Architecture (Simplified)..." -ForegroundColor Cyan
mmdc -i Talk2Data_Architecture_Simple.mmd -o Talk2Data_Architecture_Simple.png -t dark -b white -w 1400 -H 1000 -s 2

Write-Host ""
Write-Host "Generating ULTRA HIGH RESOLUTION diagrams..." -ForegroundColor Yellow
Write-Host ""

# Generate ultra high resolution diagrams
Write-Host "9. System Overview (Ultra High Resolution)..." -ForegroundColor Cyan
mmdc -i Talk2Data_System_Overview_Simple.mmd -o Talk2Data_System_Overview_Ultra.png -t neutral -b white -w 2000 -H 1500 -s 3

Write-Host "10. ZeroETL Pipeline (Ultra High Resolution)..." -ForegroundColor Cyan
mmdc -i Talk2Data_ZeroETL_Simple.mmd -o Talk2Data_ZeroETL_Ultra.png -t neutral -b white -w 2000 -H 1500 -s 3

Write-Host "11. Architecture (Ultra High Resolution)..." -ForegroundColor Cyan
mmdc -i Talk2Data_Architecture_Simple.mmd -o Talk2Data_Architecture_Ultra.png -t neutral -b white -w 2000 -H 1500 -s 3

Write-Host ""
Write-Host "=== High Quality Diagram Generation Complete ===" -ForegroundColor Green
Write-Host ""

# List generated files with sizes
Write-Host "Generated diagram files (sorted by size):" -ForegroundColor Yellow
Get-ChildItem -Name "*.png" | ForEach-Object {
    $size = (Get-Item $_).Length
    $sizeKB = [math]::Round($size / 1KB, 2)
    Write-Host "  - $_ ($sizeKB KB)" -ForegroundColor White
}

Write-Host ""
Write-Host "RECOMMENDED DIAGRAMS FOR PRESENTATIONS:" -ForegroundColor Green
Write-Host "  - Talk2Data_System_Overview_Ultra.png (Best for system overview)" -ForegroundColor White
Write-Host "  - Talk2Data_ZeroETL_Ultra.png (Best for ZeroETL process)" -ForegroundColor White
Write-Host "  - Talk2Data_Architecture_Ultra.png (Best for architecture)" -ForegroundColor White
Write-Host ""
Write-Host "RECOMMENDED DIAGRAMS FOR DOCUMENTATION:" -ForegroundColor Green
Write-Host "  - Talk2Data_System_Overview_Simple.png (Clean and readable)" -ForegroundColor White
Write-Host "  - Talk2Data_ZeroETL_Simple.png (Focused on process)" -ForegroundColor White
Write-Host "  - Talk2Data_Architecture_Simple.png (Clear architecture)" -ForegroundColor White



