FROM python:3.11-slim-bookworm
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    HF_HOME=/data/cache/huggingface \
    XDG_CACHE_HOME=/data/cache
WORKDIR /app

RUN apt-get update \
    && apt-get install -y --no-install-recommends poppler-utils tesseract-ocr tesseract-ocr-fra \
    && rm -rf /var/lib/apt/lists/*

COPY Requirements.txt ./
RUN python -m pip install --no-cache-dir torch==2.8.0 --index-url https://download.pytorch.org/whl/cpu
RUN python -m pip install --no-cache-dir -r Requirements.txt \
    "https://github.com/explosion/spacy-models/releases/download/fr_core_news_md-3.7.0/fr_core_news_md-3.7.0-py3-none-any.whl"

COPY *.py ./
COPY RAG_Chatbot/*.py ./RAG_Chatbot/
COPY routes/*.py ./routes/
COPY ocr/*.py ./ocr/
COPY summarize/*.py ./summarize/
COPY scripts/*.py ./scripts/
RUN groupadd --gid 10001 app \
    && useradd --uid 10001 --gid app --create-home app \
    && install -d -o app -g app /data /data/uploads /data/chroma /data/models /data/cache \
    && ln -s /data/uploads /app/uploads \
    && ln -s /data/chroma /app/chroma \
    && ln -s /data/models /app/models \
    && ln -s /data/cache /home/app/.cache

USER app
EXPOSE 8000
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000", "--root-path", "/api", "--forwarded-allow-ips", "*"]
