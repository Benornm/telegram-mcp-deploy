FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY probe.py ./

# Render injects $PORT; probe.py reads it (default 10000).
CMD ["python", "probe.py"]
