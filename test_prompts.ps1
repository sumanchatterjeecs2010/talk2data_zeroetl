# Test Prompts for Talk2Data ZeroETL
# This script tests various prompts to demonstrate SQL generation and responses

param(
    [string]$Prompt = "",
    [int]$WaitTime = 2
)

# Function to send chat request
function Send-ChatRequest {
    param(
        [string]$Query,
        [string]$UserId = "test-user"
    )
    
    $body = @{
        messages = @(
            @{
                role = "user"
                content = $Query
            }
        )
        user_id = $UserId
        provider = "ollama"
        model = "gemma3:4b"
        use_context = $false
        use_zeroetl = $true
    } | ConvertTo-Json -Depth 3
    
    try {
        $response = Invoke-WebRequest -Uri "http://localhost:8000/api/enhanced-chat" -Method POST -Body $body -ContentType "application/json" -TimeoutSec 30
        return $response.Content | ConvertFrom-Json
    } catch {
        Write-Host "Error: $($_.Exception.Message)"
        return $null
    }
}

Write-Host "=========================================="
Write-Host "  Talk2Data ZeroETL Prompt Testing"
Write-Host "=========================================="
Write-Host ""

# Test prompts
$testPrompts = @(
    "Show me all the medical devices in the Medtronics database",
    "What are the total sales by product category?",
    "Which devices have the most procedures performed?",
    "Show me sales trends over time",
    "What is the success rate for each medical device?",
    "Which hospitals perform the most procedures?",
    "Show me the relationship between device approval year and success rate"
)

if ($Prompt -ne "") {
    $testPrompts = @($Prompt)
}

foreach ($testPrompt in $testPrompts) {
    Write-Host "🔍 Testing Prompt: '$testPrompt'"
    Write-Host "----------------------------------------"
    
    $result = Send-ChatRequest -Query $testPrompt
    
    if ($result -and $result.status -eq "success") {
        Write-Host "✅ Status: $($result.status)"
        Write-Host "📝 Response:"
        
        $response = $result.response
        if ($response.content_type -eq "table") {
            Write-Host "   📊 Table Response:"
            $tableData = $response.content
            if ($tableData.columns) {
                Write-Host "   Columns: $($tableData.columns -join ', ')"
            }
            if ($tableData.rows) {
                Write-Host "   Rows: $($tableData.rows.Count)"
                Write-Host "   Sample data:"
                for ($i = 0; $i -lt [Math]::Min(3, $tableData.rows.Count); $i++) {
                    Write-Host "     Row $($i+1): $($tableData.rows[$i] -join ' | ')"
                }
            }
        } else {
            $content = $response.content
            if ($content.Length -gt 200) {
                Write-Host "   $($content.Substring(0, 200))..."
            } else {
                Write-Host "   $content"
            }
        }
        
        if ($response.sources) {
            Write-Host "   📚 Sources: $($response.sources.Count)"
        }
        
        if ($response.attachments) {
            Write-Host "   Attachments: $($response.attachments.Count)"
        }
        
        Write-Host "   🤖 Model: $($response.provider)/$($response.model)"
    } else {
        Write-Host "❌ Failed to get response"
        if ($result) {
            Write-Host "   Error: $($result.response.content.error)"
        }
    }
    
    Write-Host ""
    Write-Host "⏳ Waiting $WaitTime seconds before next test..."
    Start-Sleep -Seconds $WaitTime
    Write-Host ""
}

Write-Host "=========================================="
Write-Host "  Testing Complete"
Write-Host "=========================================="
