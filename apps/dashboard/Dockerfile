# ================================================================================
#   DASHBOARD — Dockerfile
#   Dash/Plotly application for urban mobility visualization
# ================================================================================

FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements and install Python dependencies
COPY requirements.txt /app/
RUN pip install --no-cache-dir -r requirements.txt

# Copy the entire dashboard app
COPY apps/dashboard/ /app/

# Expose port for dashboard
EXPOSE 8050

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
    CMD python -c "import requests; requests.get('http://localhost:8050')" || exit 1

# Run the dashboard app
CMD ["python", "app.py"]
