#!/bin/bash
set -e

# Ollama is now run in a separate container
# echo "Starting Ollama server..."
# ollama serve & 

# echo "Waiting for Ollama server to initialize..."
# sleep 5

# Model pulling is handled by the ollama-service container or manually
# echo "Checking for Ollama model..."
# if ! ollama list | grep -q "gemma3:4b"; then
#  echo "Model gemma3:4b not found. Pulling model..."
#  ollama pull gemma3:4b
#  echo "Model gemma3:4b pulled successfully."
# else
#  echo "Model gemma3:4b already exists."
# fi

# Create required directories if they don't exist
mkdir -p /app/vector_store
mkdir -p /app/docs4rag
mkdir -p /app/chathistory
mkdir -p /app/logs
mkdir -p /app/uploadedcontent
mkdir -p /app/document_index
mkdir -p /app/backups

# Set permissions
chmod -R 777 /app/logs
chmod -R 777 /app/vector_store
chmod -R 777 /app/docs4rag
chmod -R 777 /app/chathistory
chmod -R 777 /app/uploadedcontent
chmod -R 777 /app/document_index
chmod -R 777 /app/backups

# Run the application with Uvicorn using python -m to handle package context
echo "Starting Talk2Data backend server..."
# cd /app # No longer needed
# exec uvicorn main:app --host 0.0.0.0 --port 8000 
# exec python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000
# Run uvicorn directly, pointing to main:app (Python will find main.py in /app via PYTHONPATH)
exec uvicorn main:app --host 0.0.0.0 --port 8000 