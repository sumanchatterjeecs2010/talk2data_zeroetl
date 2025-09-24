# Activate virtual environment and start backend server
Set-Location "C:\suman\talk2data\talk2data_zeroetl\backend"
& "C:\suman\talk2data\talk2data_zeroetl\t2d-venv-3.12\Scripts\Activate.ps1"
uvicorn main:app --host 0.0.0.0 --port 8000 --reload

