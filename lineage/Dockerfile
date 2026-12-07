FROM python:3.11-slim-bookworm

WORKDIR /app

COPY build_lineage.py server.py ./
COPY static ./static

EXPOSE 8082

CMD ["python", "-u", "server.py"]
