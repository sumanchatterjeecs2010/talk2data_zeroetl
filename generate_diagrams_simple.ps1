# Talk2Data ZeroETL - Simple Diagram Generation Script

Write-Host "=== Talk2Data ZeroETL Diagram Generation ===" -ForegroundColor Green

# Check if Mermaid CLI is installed
Write-Host "Checking Mermaid CLI..." -ForegroundColor Yellow
mmdc --version
if ($LASTEXITCODE -ne 0) {
    Write-Host "Installing Mermaid CLI..." -ForegroundColor Red
    npm install -g @mermaid-js/mermaid-cli
}

Write-Host "Generating diagrams..." -ForegroundColor Yellow

# Generate all diagrams
mmdc -i Talk2Data_System_Overview.mmd -o Talk2Data_System_Overview.png -t dark -b transparent
mmdc -i Talk2Data_ZeroETL_Pipeline.mmd -o Talk2Data_ZeroETL_Pipeline.png -t dark -b transparent
mmdc -i Talk2Data_Data_Flow.mmd -o Talk2Data_Data_Flow.png -t dark -b transparent
mmdc -i Talk2Data_Technology_Stack.mmd -o Talk2Data_Technology_Stack.png -t dark -b transparent
mmdc -i Talk2Data_Deployment_Architecture.mmd -o Talk2Data_Deployment_Architecture.png -t dark -b transparent

Write-Host "Diagrams generated successfully!" -ForegroundColor Green
Write-Host "Check the PNG files in the current directory." -ForegroundColor White



