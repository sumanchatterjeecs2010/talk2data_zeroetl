# Talk2Data Prerequisites Installation Script
# This script installs all required system dependencies for the Talk2Data application

param(
    [switch]$SkipPython,
    [switch]$SkipNodeJS,
    [switch]$SkipGit,
    [switch]$SkipTesseract,
    [switch]$SkipPoppler,
    [switch]$SkipConda,
    [switch]$SkipOllama,
    [switch]$Force
)

Write-Host "=== Talk2Data Prerequisites Installation ===" -ForegroundColor Green
Write-Host "This script will install all required system dependencies." -ForegroundColor Yellow
Write-Host ""

# Function to check if a command exists
function Test-Command($CommandName) {
    try {
        Get-Command $CommandName -ErrorAction Stop | Out-Null
        return $true
    } catch {
        return $false
    }
}

# Function to check if a program is installed via registry
function Test-ProgramInstalled($ProgramName, $RegistryPath) {
    try {
        $installed = Get-ItemProperty -Path $RegistryPath -ErrorAction SilentlyContinue
        return $installed -ne $null
    } catch {
        return $false
    }
}

# Function to download and install from URL
function Install-FromUrl($Url, $InstallerPath, $Arguments, $Description) {
    Write-Host "Installing $Description..." -ForegroundColor Cyan
    
    try {
        # Create temp directory
        $tempDir = "$env:TEMP\talk2data_install"
        if (-not (Test-Path $tempDir)) {
            New-Item -ItemType Directory -Path $tempDir -Force | Out-Null
        }
        
        $fullInstallerPath = "$tempDir\$InstallerPath"
        
        # Download installer
        Write-Host "Downloading $Description installer..."
        Invoke-WebRequest -Uri $Url -OutFile $fullInstallerPath -UseBasicParsing
        
        # Install silently
        Write-Host "Installing $Description (this may take a few minutes)..."
        Start-Process -FilePath $fullInstallerPath -ArgumentList $Arguments -Wait
        
        # Clean up
        Remove-Item $fullInstallerPath -Force -ErrorAction SilentlyContinue
        
        Write-Host "$Description installed successfully!" -ForegroundColor Green
        return $true
    } catch {
        Write-Host "Error installing $Description`: $_" -ForegroundColor Red
        return $false
    }
}

# Function to install via winget
function Install-ViaWinget($PackageId, $Description) {
    Write-Host "Installing $Description via winget..." -ForegroundColor Cyan
    
    try {
        winget install $PackageId --accept-source-agreements --accept-package-agreements
        Write-Host "$Description installed successfully!" -ForegroundColor Green
        return $true
    } catch {
        Write-Host "Error installing $Description via winget`: $_" -ForegroundColor Red
        return $false
    }
}

# Function to install via Chocolatey
function Install-ViaChocolatey($PackageName, $Description) {
    Write-Host "Installing $Description via Chocolatey..." -ForegroundColor Cyan
    
    try {
        choco install $PackageName -y
        Write-Host "$Description installed successfully!" -ForegroundColor Green
        return $true
    } catch {
        Write-Host "Error installing $Description via Chocolatey`: $_" -ForegroundColor Red
        return $false
    }
}

# Check if running as administrator
$isAdmin = ([Security.Principal.WindowsPrincipal] [Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole] "Administrator")

if (-not $isAdmin) {
    Write-Host "Warning: This script is not running as Administrator." -ForegroundColor Yellow
    Write-Host "Some installations may require elevated privileges." -ForegroundColor Yellow
    Write-Host ""
}

# 1. Check and Install Python
if (-not $SkipPython) {
    Write-Host "=== Checking Python Installation ===" -ForegroundColor Green
    
    if (Test-Command "python") {
        $pythonVersion = python --version 2>&1
        Write-Host "Python is already installed: $pythonVersion" -ForegroundColor Green
        
        # Check if version is 3.12+
        if ($pythonVersion -match "Python (\d+\.\d+)") {
            $version = [version]$matches[1]
            if ($version -lt [version]"3.12") {
                Write-Host "Warning: Python version $version is below recommended 3.12" -ForegroundColor Yellow
                if ($Force) {
                    Write-Host "Installing latest Python due to --Force flag..." -ForegroundColor Yellow
                    $pythonInstalled = Install-ViaWinget "Python.Python.3.12" "Python 3.12"
                }
            }
        }
    } else {
        Write-Host "Python not found. Installing Python 3.12..." -ForegroundColor Yellow
        $pythonInstalled = Install-ViaWinget "Python.Python.3.12" "Python 3.12"
        
        if (-not $pythonInstalled) {
            # Fallback to direct download
            $pythonUrl = "https://www.python.org/ftp/python/3.12.8/python-3.12.8-amd64.exe"
            $pythonInstalled = Install-FromUrl -Url $pythonUrl -InstallerPath "python-3.12.8-amd64.exe" -Arguments "/quiet", "InstallAllUsers=1", "PrependPath=1" -Description "Python 3.12"
        }
    }
    Write-Host ""
}

# 2. Check and Install Node.js
if (-not $SkipNodeJS) {
    Write-Host "=== Checking Node.js Installation ===" -ForegroundColor Green
    
    if (Test-Command "node") {
        $nodeVersion = node --version
        Write-Host "Node.js is already installed: $nodeVersion" -ForegroundColor Green
        
        # Check if version is 18+
        if ($nodeVersion -match "v(\d+)") {
            $version = [int]$matches[1]
            if ($version -lt 18) {
                Write-Host "Warning: Node.js version $version is below recommended 18" -ForegroundColor Yellow
                if ($Force) {
                    Write-Host "Installing latest Node.js due to --Force flag..." -ForegroundColor Yellow
                    $nodeInstalled = Install-ViaWinget "OpenJS.NodeJS" "Node.js"
                }
            }
        }
    } else {
        Write-Host "Node.js not found. Installing Node.js..." -ForegroundColor Yellow
        $nodeInstalled = Install-ViaWinget "OpenJS.NodeJS" "Node.js"
        
        if (-not $nodeInstalled) {
            # Fallback to direct download
            $nodeUrl = "https://nodejs.org/dist/v20.11.0/node-v20.11.0-x64.msi"
            $nodeInstalled = Install-FromUrl -Url $nodeUrl -InstallerPath "node-v20.11.0-x64.msi" -Arguments "/quiet" -Description "Node.js"
        }
    }
    Write-Host ""
}

# 3. Check and Install Git
if (-not $SkipGit) {
    Write-Host "=== Checking Git Installation ===" -ForegroundColor Green
    
    if (Test-Command "git") {
        $gitVersion = git --version
        Write-Host "Git is already installed: $gitVersion" -ForegroundColor Green
    } else {
        Write-Host "Git not found. Installing Git..." -ForegroundColor Yellow
        $gitInstalled = Install-ViaWinget "Git.Git" "Git"
        
        if (-not $gitInstalled) {
            # Fallback to direct download
            $gitUrl = "https://github.com/git-for-windows/git/releases/download/v2.43.0.windows.1/Git-2.43.0-64-bit.exe"
            $gitInstalled = Install-FromUrl -Url $gitUrl -InstallerPath "Git-2.43.0-64-bit.exe" -Arguments "/VERYSILENT", "/NORESTART" -Description "Git"
        }
    }
    Write-Host ""
}

# 4. Check and Install Tesseract OCR
if (-not $SkipTesseract) {
    Write-Host "=== Checking Tesseract OCR Installation ===" -ForegroundColor Green
    
    if (Test-Command "tesseract") {
        $tesseractVersion = tesseract --version 2>&1 | Select-String "tesseract"
        Write-Host "Tesseract OCR is already installed: $tesseractVersion" -ForegroundColor Green
    } else {
        Write-Host "Tesseract OCR not found. Installing Tesseract..." -ForegroundColor Yellow
        
        # Try Chocolatey first (if available)
        if (Test-Command "choco") {
            $tesseractInstalled = Install-ViaChocolatey "tesseract" "Tesseract OCR"
        }
        
        if (-not $tesseractInstalled) {
            # Try winget
            $tesseractInstalled = Install-ViaWinget "UB-Mannheim.TesseractOCR" "Tesseract OCR"
        }
        
        if (-not $tesseractInstalled) {
            Write-Host "Failed to install Tesseract via package managers." -ForegroundColor Red
            Write-Host "Please install Tesseract manually from: https://github.com/UB-Mannheim/tesseract/wiki" -ForegroundColor Yellow
        }
    }
    Write-Host ""
}

# 5. Check and Install Poppler
if (-not $SkipPoppler) {
    Write-Host "=== Checking Poppler Installation ===" -ForegroundColor Green
    
    if (Test-Command "pdftoppm") {
        Write-Host "Poppler is already installed (pdftoppm found)" -ForegroundColor Green
    } else {
        Write-Host "Poppler not found. Installing Poppler..." -ForegroundColor Yellow
        
        # Try Chocolatey first (if available)
        if (Test-Command "choco") {
            $popplerInstalled = Install-ViaChocolatey "poppler" "Poppler"
        }
        
        if (-not $popplerInstalled) {
            Write-Host "Failed to install Poppler via Chocolatey." -ForegroundColor Red
            Write-Host "Please install Poppler manually from: https://blog.alivate.com.au/poppler-windows/" -ForegroundColor Yellow
            Write-Host "Or use Chocolatey: choco install poppler" -ForegroundColor Yellow
        }
    }
    Write-Host ""
}

# 6. Check and Install Conda (handled by run_backend.ps1 but included here for completeness)
if (-not $SkipConda) {
    Write-Host "=== Checking Conda Installation ===" -ForegroundColor Green
    
    $condaPath = "$env:USERPROFILE\miniconda3\Scripts\conda.exe"
    if (Test-Path $condaPath) {
        Write-Host "Conda is already installed at: $condaPath" -ForegroundColor Green
    } else {
        Write-Host "Conda not found. This will be installed automatically by run_backend.ps1" -ForegroundColor Yellow
        Write-Host "You can also install it manually from: https://docs.conda.io/en/latest/miniconda.html" -ForegroundColor Yellow
    }
    Write-Host ""
}

# 7. Check and Install Ollama
if (-not $SkipOllama) {
    Write-Host "=== Checking Ollama Installation ===" -ForegroundColor Green
    
    if (Test-Command "ollama") {
        $ollamaVersion = ollama --version
        Write-Host "Ollama is already installed: $ollamaVersion" -ForegroundColor Green
        
        # Check if gemma3:4b model is available
        Write-Host "Checking for gemma3:4b model..." -ForegroundColor Cyan
        $modelCheck = ollama list | Select-String -Pattern "gemma3:4b"
        
        if ($modelCheck) {
            Write-Host "gemma3:4b model is already installed" -ForegroundColor Green
        } else {
            Write-Host "gemma3:4b model not found. Installing..." -ForegroundColor Yellow
            try {
                Write-Host "Downloading gemma3:4b model (this may take several minutes depending on your internet speed)..." -ForegroundColor Cyan
                ollama pull gemma3:4b
                Write-Host "gemma3:4b model installed successfully!" -ForegroundColor Green
            } catch {
                Write-Host "Error installing gemma3:4b model: $_" -ForegroundColor Red
                Write-Host "You can install it manually later with: ollama pull gemma3:4b" -ForegroundColor Yellow
            }
        }
    } else {
        Write-Host "Ollama not found. Installing Ollama..." -ForegroundColor Yellow
        
        # Try winget first
        $ollamaInstalled = Install-ViaWinget "Ollama.Ollama" "Ollama"
        
        if (-not $ollamaInstalled) {
            # Fallback to direct download
            $ollamaUrl = "https://github.com/ollama/ollama/releases/latest/download/ollama-windows-amd64.msi"
            $ollamaInstalled = Install-FromUrl -Url $ollamaUrl -InstallerPath "ollama-windows-amd64.msi" -Arguments "/quiet" -Description "Ollama"
        }
        
        if ($ollamaInstalled) {
            Write-Host "Ollama installed successfully. Starting Ollama service..." -ForegroundColor Green
            
            # Start Ollama service
            try {
                Start-Process -FilePath "ollama" -ArgumentList "serve" -WindowStyle Hidden
                Write-Host "Ollama service started successfully!" -ForegroundColor Green
                
                # Wait a moment for service to start
                Start-Sleep -Seconds 3
                
                # Install gemma3:4b model
                Write-Host "Installing gemma3:4b model (this may take several minutes)..." -ForegroundColor Cyan
                ollama pull gemma3:4b
                Write-Host "gemma3:4b model installed successfully!" -ForegroundColor Green
            } catch {
                Write-Host "Error starting Ollama service or installing model: $_" -ForegroundColor Red
                Write-Host "Please start Ollama manually and install the model with: ollama pull gemma3:4b" -ForegroundColor Yellow
            }
        } else {
            Write-Host "Failed to install Ollama via package managers." -ForegroundColor Red
            Write-Host "Please install Ollama manually from: https://ollama.ai/download" -ForegroundColor Yellow
        }
    }
    Write-Host ""
}

# 8. Check and Install Chocolatey (if not present)
Write-Host "=== Checking Chocolatey Installation ===" -ForegroundColor Green

if (Test-Command "choco") {
    Write-Host "Chocolatey is already installed" -ForegroundColor Green
} else {
    Write-Host "Chocolatey not found. Installing Chocolatey..." -ForegroundColor Yellow
    
    try {
        Set-ExecutionPolicy Bypass -Scope Process -Force
        [System.Net.ServicePointManager]::SecurityProtocol = [System.Net.ServicePointManager]::SecurityProtocol -bor 3072
        iex ((New-Object System.Net.WebClient).DownloadString('https://community.chocolatey.org/install.ps1'))
        Write-Host "Chocolatey installed successfully!" -ForegroundColor Green
    } catch {
        Write-Host "Error installing Chocolatey: $_" -ForegroundColor Red
        Write-Host "Please install Chocolatey manually from: https://chocolatey.org/install" -ForegroundColor Yellow
    }
}
Write-Host ""

# 9. Check and Install winget (if not present)
Write-Host "=== Checking winget Installation ===" -ForegroundColor Green

if (Test-Command "winget") {
    Write-Host "winget is already installed" -ForegroundColor Green
} else {
    Write-Host "winget not found. Installing winget..." -ForegroundColor Yellow
    
    try {
        # Try to install winget via Microsoft Store
        Start-Process "ms-windows-store://pdp/?productid=9NBLGGH4NNS1" -Wait
        Write-Host "Please install winget from the Microsoft Store that just opened" -ForegroundColor Yellow
    } catch {
        Write-Host "Error opening Microsoft Store for winget installation" -ForegroundColor Red
        Write-Host "Please install winget manually from the Microsoft Store" -ForegroundColor Yellow
    }
}
Write-Host ""

# 10. Refresh Environment Variables
Write-Host "=== Refreshing Environment Variables ===" -ForegroundColor Green

try {
    # Refresh PATH and other environment variables
    $env:PATH = [System.Environment]::GetEnvironmentVariable("PATH", "Machine") + ";" + [System.Environment]::GetEnvironmentVariable("PATH", "User")
    
    # Reload environment variables
    $env:PYTHONPATH = ""
    $env:NODE_PATH = ""
    
    Write-Host "Environment variables refreshed successfully!" -ForegroundColor Green
} catch {
    Write-Host "Warning: Could not refresh all environment variables. A system restart may be required." -ForegroundColor Yellow
}
Write-Host ""

# 11. Final Verification
Write-Host "=== Final Verification ===" -ForegroundColor Green

$verificationResults = @()

# Check Python
if (Test-Command "python") {
    $pythonVersion = python --version 2>&1
    $verificationResults += "[OK] Python: $pythonVersion"
} else {
    $verificationResults += "[FAIL] Python: Not found"
}

# Check Node.js
if (Test-Command "node") {
    $nodeVersion = node --version
    $verificationResults += "[OK] Node.js: $nodeVersion"
} else {
    $verificationResults += "[FAIL] Node.js: Not found"
}

# Check npm
if (Test-Command "npm") {
    $npmVersion = npm --version
    $verificationResults += "[OK] npm: $npmVersion"
} else {
    $verificationResults += "[FAIL] npm: Not found"
}

# Check Git
if (Test-Command "git") {
    $gitVersion = git --version
    $verificationResults += "[OK] Git: $gitVersion"
} else {
    $verificationResults += "[FAIL] Git: Not found"
}

# Check Tesseract
if (Test-Command "tesseract") {
    $tesseractVersion = tesseract --version 2>&1 | Select-String "tesseract"
    $verificationResults += "[OK] Tesseract: $tesseractVersion"
} else {
    $verificationResults += "[FAIL] Tesseract: Not found"
}

# Check Poppler
if (Test-Command "pdftoppm") {
    $verificationResults += "[OK] Poppler: Installed"
} else {
    $verificationResults += "[FAIL] Poppler: Not found"
}

# Check Ollama
if (Test-Command "ollama") {
    $ollamaVersion = ollama --version
    $verificationResults += "[OK] Ollama: $ollamaVersion"
    
    # Check if gemma3:4b model is available
    $modelCheck = ollama list | Select-String -Pattern "gemma3:4b"
    if ($modelCheck) {
        $verificationResults += "[OK] gemma3:4b model: Installed"
    } else {
        $verificationResults += "[FAIL] gemma3:4b model: Not found"
    }
} else {
    $verificationResults += "[FAIL] Ollama: Not found"
}

# Display verification results
foreach ($result in $verificationResults) {
    if ($result.StartsWith("[OK]")) {
        Write-Host $result -ForegroundColor Green
    } else {
        Write-Host $result -ForegroundColor Red
    }
}

Write-Host ""
Write-Host "=== Installation Summary ===" -ForegroundColor Green

$failedCount = ($verificationResults | Where-Object { $_.StartsWith("[FAIL]") }).Count

if ($failedCount -eq 0) {
    Write-Host "SUCCESS: All prerequisites installed successfully!" -ForegroundColor Green
    Write-Host "You can now run the Talk2Data application:" -ForegroundColor Yellow
    Write-Host "  Backend: .\run_backend.ps1" -ForegroundColor Cyan
    Write-Host "  Frontend: .\run_frontend.ps1" -ForegroundColor Cyan
} else {
    Write-Host "WARNING: Some prerequisites failed to install ($failedCount failed)" -ForegroundColor Yellow
    Write-Host "Please check the failed items above and install them manually." -ForegroundColor Yellow
    Write-Host "You may need to restart your system after installing some components." -ForegroundColor Yellow
}

Write-Host ""
Write-Host "Note: If you encounter issues with environment variables," -ForegroundColor Yellow
Write-Host "please restart your PowerShell session or restart your computer." -ForegroundColor Yellow