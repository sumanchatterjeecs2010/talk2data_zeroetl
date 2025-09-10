# Talk2Data Environment Setup

## Prerequisites Installation
```powershell
# Run the prerequisites installer (installs Python 3.12, Node.js, Git, Tesseract, Poppler)
.\install_prerequisites.ps1
```

## Python Virtual Environment Setup
```powershell
# Create virtual environment with Python 3.12
python -m venv t2d-venv-3.12

# Activate virtual environment
t2d-venv-3.12\Scripts\activate

# Deactivate when done
deactivate
```

## Backend Setup
```powershell
# Upgrade pip
python -m pip install --upgrade pip

# Install backend dependencies
pip install -r backend/requirements.txt

# For faiss-cpu (handled automatically by run_backend.ps1)
conda install -c conda-forge faiss-cpu
```

## Starting the Application

### Backend
```powershell
# Start backend server (handles all setup automatically)
.\run_backend.ps1
```

### Frontend
```powershell
# Start frontend development server
.\run_frontend.ps1
```

## Alternative Manual Setup

### Backend (Manual)
```powershell
cd backend
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

### Frontend (Manual)
```powershell
cd frontend
npm run dev
```

## System Requirements
- Python 3.12+
- Node.js 18+
- Git
- Tesseract OCR 5.3.0+
- Poppler (for PDF processing)
- Conda (for faiss-cpu)

