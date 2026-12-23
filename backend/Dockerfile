FROM python:3.13-slim
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 && rm -rf /var/lib/apt/lists/*
COPY requirements.txt ./
COPY rag/requirements.txt rag/
RUN pip install --no-cache-dir -r requirements.txt
COPY rag/ rag/
COPY knowledge_base/processed/chunks.json knowledge_base/processed/
RUN python rag/retrieval.py --build
COPY main.py agent.py sample_request.json ./
COPY models/ models/
EXPOSE 8000
CMD ["python","-m","uvicorn","main:app","--host","0.0.0.0","--port","8000"]
