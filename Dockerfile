FROM python:3.12-slim
WORKDIR /app
COPY . .
RUN useradd -m appuser && mkdir -p /data && chown -R appuser /app /data
USER appuser
ENV PORT=8765 BVQ_DB=/data/bharatvoice.db PYTHONUNBUFFERED=1
EXPOSE 8765
HEALTHCHECK --interval=30s --timeout=3s CMD python3 -c "import urllib.request;urllib.request.urlopen('http://localhost:8765/api/health')"
CMD ["python3", "server.py"]
