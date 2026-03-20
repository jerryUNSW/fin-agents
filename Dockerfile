FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    g++ \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy project
COPY . .

# Create persistent directories
RUN mkdir -p memory logs knowledge/buffett/raw knowledge/buffett/processed knowledge/buffett/vectordb

# Build knowledge base at image build time
RUN python knowledge/download_buffett.py && python knowledge/scrape_buffett.py

# Run all agents
CMD ["python", "-u", "main.py"]
