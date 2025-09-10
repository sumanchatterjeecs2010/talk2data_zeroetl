# Use an official Python runtime as a parent image
# Using slim-bookworm for a smaller image size
FROM python:3.11-slim-bookworm

# Set environment variables
ENV PYTHONDONTWRITEBYTECODE 1
ENV PYTHONUNBUFFERED 1
ENV POETRY_NO_INTERACTION=1

# Set work directory
WORKDIR /app

# Install system dependencies (if any are needed, e.g., for specific libraries)
# RUN apt-get update && apt-get install -y --no-install-recommends \
#     build-essential \
#     # Add other dependencies here
#  && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
# Copy only requirements first to leverage Docker cache
COPY ./backend/requirements.txt /app/backend/requirements.txt
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r /app/backend/requirements.txt

# Copy the backend application code into the container
# Copy the entire backend directory
COPY ./backend /app/backend

# Copy the project root files that might be needed (e.g., .env if used directly, unlikely)
# COPY .env /app/.env 

# Expose port 8000 for the backend application
EXPOSE 8000

# Define the command to run the application
# Use 0.0.0.0 to allow connections from other containers/host
CMD ["uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8000"] 