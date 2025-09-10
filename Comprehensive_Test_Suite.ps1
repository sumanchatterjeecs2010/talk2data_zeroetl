# Talk2Data Comprehensive Test Suite
# This script performs end-to-end testing of the Talk2Data system

param(
    [string]$BaseUrl = "http://localhost:8000",
    [string]$TestUserId = "comprehensive-test",
    [switch]$UseOpenAI = $true,
    [string]$Model = "gpt-4o"
)

Write-Host "=== TALK2DATA COMPREHENSIVE TEST SUITE ===" -ForegroundColor Green
Write-Host "Base URL: $BaseUrl" -ForegroundColor Yellow
Write-Host "LLM Provider: $(if($UseOpenAI) {'OpenAI'} else {'Ollama'})" -ForegroundColor Yellow
Write-Host "Model: $Model" -ForegroundColor Yellow
Write-Host ""

# Test configuration
$headers = @{
    "Content-Type" = "application/json"
}

# Test results tracking
$testResults = @{
    Total = 0
    Passed = 0
    Failed = 0
    Details = @()
}

function Test-BackendHealth {
    Write-Host "=== PHASE 1: BACKEND HEALTH CHECK ===" -ForegroundColor Cyan
    Write-Host ""
    
    try {
        $response = Invoke-RestMethod -Uri "$BaseUrl/health" -Method GET -TimeoutSec 10
        Write-Host "✅ Backend Health: $($response.status)" -ForegroundColor Green
        return $true
    }
    catch {
        Write-Host "❌ Backend Health Check Failed: $($_.Exception.Message)" -ForegroundColor Red
        return $false
    }
}

function Test-DuckDBCatalog {
    Write-Host "=== PHASE 2: DUCKDB CATALOG CHECK ===" -ForegroundColor Cyan
    Write-Host ""
    
    try {
        $response = Invoke-RestMethod -Uri "$BaseUrl/api/duckdb-catalog" -Method GET -TimeoutSec 10
        Write-Host "✅ DuckDB Catalog: $($response.schemas.Count) schemas found" -ForegroundColor Green
        
        $totalTables = 0
        foreach ($schema in $response.schemas) {
            $totalTables += $schema.tables.Count
            Write-Host "  Schema: $($schema.name) - $($schema.tables.Count) tables" -ForegroundColor Gray
        }
        Write-Host "  Total Tables: $totalTables" -ForegroundColor Gray
        return $true
    }
    catch {
        Write-Host "❌ DuckDB Catalog Check Failed: $($_.Exception.Message)" -ForegroundColor Red
        return $false
    }
}

function Invoke-TestQuery {
    param(
        [string]$TestName,
        [string]$Prompt,
        [string]$ExpectedIntent,
        [string]$ExpectedDataType = "any",
        [int]$TimeoutSeconds = 30
    )
    
    $testResults.Total++
    Write-Host "--- Test: $TestName ---" -ForegroundColor Yellow
    Write-Host "Prompt: $Prompt" -ForegroundColor Gray
    Write-Host "Expected Intent: $ExpectedIntent" -ForegroundColor Gray
    
    $body = @{
        messages = @(
            @{
                role = "user"
                content = $Prompt
            }
        )
        user_id = $TestUserId
        use_context = $true
        use_kg = $true
        provider = if($UseOpenAI) { "openai" } else { "ollama" }
        model = $Model
    } | ConvertTo-Json -Depth 3
    
    try {
        $response = Invoke-RestMethod -Uri "$BaseUrl/api/enhanced-chat" -Method POST -Body $body -Headers $headers -TimeoutSec $TimeoutSeconds
        
        $actualIntent = $response.response.intent
        $hasTableData = $response.response.attachments.Count -gt 0
        $hasTextContent = $response.response.content.Length -gt 0
        $responseLength = $response.response.content.Length
        
        Write-Host "✅ Response received" -ForegroundColor Green
        Write-Host "  Intent: $actualIntent" -ForegroundColor Gray
        Write-Host "  Response Length: $responseLength characters" -ForegroundColor Gray
        Write-Host "  Table Attachments: $($response.response.attachments.Count)" -ForegroundColor Gray
        Write-Host "  Sources: $($response.response.sources.Count)" -ForegroundColor Gray
        
        if ($hasTableData) {
            $tableData = $response.response.attachments[0].data
            Write-Host "  Table Columns: $($tableData.columns -join ', ')" -ForegroundColor Gray
            Write-Host "  Table Rows: $($tableData.rows.Count)" -ForegroundColor Gray
            if ($tableData.rows.Count -gt 0) {
                Write-Host "  Sample Row: $($tableData.rows[0] -join ', ')" -ForegroundColor Gray
            }
        }
        
        # Determine if test passed
        $intentMatch = $actualIntent -eq $ExpectedIntent
        $dataTypeMatch = switch ($ExpectedDataType) {
            "table" { $hasTableData }
            "text" { $hasTextContent -and -not $hasTableData }
            "hybrid" { $hasTableData -and $hasTextContent }
            "any" { $hasTextContent -or $hasTableData }
        }
        
        $testPassed = $intentMatch -and $dataTypeMatch
        
        if ($testPassed) {
            Write-Host "✅ TEST PASSED" -ForegroundColor Green
            $testResults.Passed++
        } else {
            Write-Host "❌ TEST FAILED" -ForegroundColor Red
            Write-Host "  Intent Match: $intentMatch (Expected: $ExpectedIntent, Actual: $actualIntent)" -ForegroundColor Red
            Write-Host "  Data Type Match: $dataTypeMatch (Expected: $ExpectedDataType)" -ForegroundColor Red
            $testResults.Failed++
        }
        
        $testResults.Details += @{
            TestName = $TestName
            Prompt = $Prompt
            ExpectedIntent = $ExpectedIntent
            ActualIntent = $actualIntent
            ExpectedDataType = $ExpectedDataType
            HasTableData = $hasTableData
            HasTextContent = $hasTextContent
            ResponseLength = $responseLength
            Passed = $testPassed
            Error = $null
        }
        
        Write-Host ""
        return $testPassed
    }
    catch {
        Write-Host "❌ TEST FAILED: $($_.Exception.Message)" -ForegroundColor Red
        $testResults.Failed++
        
        $testResults.Details += @{
            TestName = $TestName
            Prompt = $Prompt
            ExpectedIntent = $ExpectedIntent
            ActualIntent = "ERROR"
            ExpectedDataType = $ExpectedDataType
            HasTableData = $false
            HasTextContent = $false
            ResponseLength = 0
            Passed = $false
            Error = $_.Exception.Message
        }
        
        Write-Host ""
        return $false
    }
}

function Show-TestResults {
    Write-Host "=== COMPREHENSIVE TEST RESULTS ===" -ForegroundColor Cyan
    Write-Host ""
    Write-Host "Total Tests: $($testResults.Total)" -ForegroundColor White
    Write-Host "Passed: $($testResults.Passed)" -ForegroundColor Green
    Write-Host "Failed: $($testResults.Failed)" -ForegroundColor Red
    Write-Host "Success Rate: $([math]::Round(($testResults.Passed / $testResults.Total) * 100, 2))%" -ForegroundColor Yellow
    Write-Host ""
    
    # Intent classification accuracy
    $intentTests = $testResults.Details | Where-Object { $_.Error -eq $null }
    $intentMatches = $intentTests | Where-Object { $_.ExpectedIntent -eq $_.ActualIntent }
    $intentAccuracy = if ($intentTests.Count -gt 0) { [math]::Round(($intentMatches.Count / $intentTests.Count) * 100, 2) } else { 0 }
    
    Write-Host "Intent Classification Accuracy: $intentAccuracy%" -ForegroundColor Yellow
    Write-Host ""
    
    # Detailed results
    Write-Host "=== DETAILED TEST RESULTS ===" -ForegroundColor Cyan
    foreach ($test in $testResults.Details) {
        $status = if ($test.Passed) { "✅ PASS" } else { "❌ FAIL" }
        Write-Host "$status $($test.TestName)" -ForegroundColor $(if ($test.Passed) { "Green" } else { "Red" })
        Write-Host "  Intent: $($test.ExpectedIntent) → $($test.ActualIntent)" -ForegroundColor Gray
        Write-Host "  Data: $($test.ExpectedDataType) (Table: $($test.HasTableData), Text: $($test.HasTextContent))" -ForegroundColor Gray
        if ($test.Error) {
            Write-Host "  Error: $($test.Error)" -ForegroundColor Red
        }
        Write-Host ""
    }
}

# Main execution
Write-Host "Starting comprehensive testing..." -ForegroundColor Green
Write-Host ""

# Phase 1: Health Checks
$backendHealthy = Test-BackendHealth
if (-not $backendHealthy) {
    Write-Host "❌ Backend is not healthy. Cannot proceed with testing." -ForegroundColor Red
    exit 1
}

$catalogHealthy = Test-DuckDBCatalog
if (-not $catalogHealthy) {
    Write-Host "❌ DuckDB catalog is not accessible. Cannot proceed with testing." -ForegroundColor Red
    exit 1
}

Write-Host ""

# Phase 2: Structured Data Intelligence Tests
Write-Host "=== PHASE 3: STRUCTURED DATA INTELLIGENCE TESTS ===" -ForegroundColor Cyan
Write-Host ""

Invoke-TestQuery -TestName "Basic Product Query" -Prompt "Show me all products" -ExpectedIntent "duckdb" -ExpectedDataType "table"
Invoke-TestQuery -TestName "Revenue Analysis" -Prompt "Show me the total revenue by product for the last quarter" -ExpectedIntent "duckdb" -ExpectedDataType "table"
Invoke-TestQuery -TestName "Device Success Rates" -Prompt "What are the device success rates?" -ExpectedIntent "duckdb" -ExpectedDataType "table"
Invoke-TestQuery -TestName "Regional Sales Analysis" -Prompt "Show me sales by region" -ExpectedIntent "duckdb" -ExpectedDataType "table"

# Phase 3: Document Intelligence Tests
Write-Host "=== PHASE 4: DOCUMENT INTELLIGENCE TESTS ===" -ForegroundColor Cyan
Write-Host ""

Invoke-TestQuery -TestName "Company Information" -Prompt "What is Medtronic's business strategy?" -ExpectedIntent "rag" -ExpectedDataType "text"
Invoke-TestQuery -TestName "Clinical Trial Information" -Prompt "What clinical trials are mentioned in the documents?" -ExpectedIntent "rag" -ExpectedDataType "text"
Invoke-TestQuery -TestName "Financial Information" -Prompt "What are the financial highlights mentioned in the reports?" -ExpectedIntent "rag" -ExpectedDataType "text"

# Phase 4: Hybrid Intelligence Tests
Write-Host "=== PHASE 5: HYBRID INTELLIGENCE TESTS ===" -ForegroundColor Cyan
Write-Host ""

Invoke-TestQuery -TestName "Sales with Business Context" -Prompt "Show me sales figures for pacemakers and explain how they relate to the business strategy outlined in the reports" -ExpectedIntent "hybrid" -ExpectedDataType "hybrid"
Invoke-TestQuery -TestName "Device Performance with Clinical Context" -Prompt "Show device success rates and explain clinical trial documents" -ExpectedIntent "hybrid" -ExpectedDataType "hybrid"
Invoke-TestQuery -TestName "Revenue Analysis with Market Context" -Prompt "Show me the revenue breakdown by product and explain the market trends mentioned in the company documents" -ExpectedIntent "hybrid" -ExpectedDataType "hybrid"

# Phase 5: Advanced Scenario Tests
Write-Host "=== PHASE 6: ADVANCED SCENARIO TESTS ===" -ForegroundColor Cyan
Write-Host ""

Invoke-TestQuery -TestName "Executive Dashboard Query" -Prompt "Give me a comprehensive overview of our business performance including key metrics and strategic insights" -ExpectedIntent "hybrid" -ExpectedDataType "hybrid"
Invoke-TestQuery -TestName "Competitive Intelligence" -Prompt "How do our device success rates compare to industry standards mentioned in our market research?" -ExpectedIntent "hybrid" -ExpectedDataType "hybrid"

# Show final results
Show-TestResults

Write-Host "=== TEST SUITE COMPLETED ===" -ForegroundColor Green
