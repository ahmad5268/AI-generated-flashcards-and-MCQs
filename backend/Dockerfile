# Use an official Python runtime as a parent image
FROM python:3.11-slim

# Set the working directory in the container
WORKDIR /app

# Install system dependencies required by your Python packages (e.g., for OCR and image processing)
# This is a non-interactive installation to prevent it from getting stuck.
ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    tesseract-ocr \
    libgl1 \
    && rm -rf /var/lib/apt/lists/*

# Copy the requirements file first to leverage Docker's layer caching
COPY requirements.txt .

# Install Python dependencies
# Use --no-cache-dir to keep the image size small
RUN pip install --no-cache-dir -r requirements.txt

# Now, copy your application code and models
# This assumes your Dockerfile is in the project root
COPY ./backend ./backend
COPY ./saved_models ./saved_models

# Make port 8000 available to the world outside this container
EXPOSE 8000

# Define the command to run your app using Uvicorn with multiple workers
# This is the production run command.
CMD ["uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "4"]