FROM python:3.12-slim AS builder

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt


FROM python:3.12-slim

RUN useradd -m -u 1000 botuser
WORKDIR /app

COPY --from=builder /install /usr/local
COPY src/ ./src/

USER botuser

CMD ["python", "-m", "src.main"]
