# Talk2Data ZeroETL - Optimal Diagram Generation Script
# Uses the latest configuration settings that produced the best quality diagrams

Write-Host "=== Talk2Data ZeroETL Optimal Diagram Generation ===" -ForegroundColor Green
Write-Host ""

# Check if Mermaid CLI is installed
Write-Host "Checking Mermaid CLI..." -ForegroundColor Yellow
mmdc --version
if ($LASTEXITCODE -ne 0) {
    Write-Host "Installing Mermaid CLI..." -ForegroundColor Red
    npm install -g @mermaid-js/mermaid-cli
}

Write-Host ""
Write-Host "Generating diagrams with OPTIMAL configuration settings..." -ForegroundColor Yellow
Write-Host "Configuration: neutral theme, white background, 2000x1500 resolution, 3x scale" -ForegroundColor Cyan
Write-Host ""

# Generate all diagrams with optimal settings
Write-Host "1. System Overview..." -ForegroundColor Cyan
mmdc -i Talk2Data_System_Overview.mmd -o Talk2Data_System_Overview.png -t neutral -b white -w 2000 -H 1500 -s 3

Write-Host "2. ZeroETL Pipeline..." -ForegroundColor Cyan
mmdc -i Talk2Data_ZeroETL_Pipeline.mmd -o Talk2Data_ZeroETL_Pipeline.png -t neutral -b white -w 2000 -H 1500 -s 3

Write-Host "3. Data Flow..." -ForegroundColor Cyan
mmdc -i Talk2Data_Data_Flow.mmd -o Talk2Data_Data_Flow.png -t neutral -b white -w 2000 -H 1500 -s 3

Write-Host "4. Technology Stack..." -ForegroundColor Cyan
mmdc -i Talk2Data_Technology_Stack.mmd -o Talk2Data_Technology_Stack.png -t neutral -b white -w 2000 -H 1500 -s 3

Write-Host "5. Deployment Architecture..." -ForegroundColor Cyan
mmdc -i Talk2Data_Deployment_Architecture.mmd -o Talk2Data_Deployment_Architecture.png -t neutral -b white -w 2000 -H 1500 -s 3

Write-Host ""
Write-Host "=== Optimal Diagram Generation Complete ===" -ForegroundColor Green
Write-Host ""

# List generated files with sizes
Write-Host "Generated diagram files (sorted by size):" -ForegroundColor Yellow
Get-ChildItem -Name "*.png" | ForEach-Object {
    $size = (Get-Item $_).Length
    $sizeKB = [math]::Round($size / 1KB, 2)
    Write-Host "  - $_ ($sizeKB KB)" -ForegroundColor White
}

Write-Host ""
Write-Host "OPTIMAL CONFIGURATION USED:" -ForegroundColor Green
Write-Host "  - Theme: neutral (professional appearance)" -ForegroundColor White
Write-Host "  - Background: white (best for printing and presentations)" -ForegroundColor White
Write-Host "  - Resolution: 2000x1500 pixels (high quality)" -ForegroundColor White
Write-Host "  - Scale: 3x (crisp text and lines)" -ForegroundColor White
Write-Host ""
Write-Host "These diagrams are now enterprise-ready with optimal quality!" -ForegroundColor Green



