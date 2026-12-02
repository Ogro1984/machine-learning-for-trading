FROM python:3.13-slim

WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1

COPY pyproject.toml ./
COPY recibos ./recibos
RUN pip install --no-cache-dir ".[dev]"

RUN useradd --create-home recibos && mkdir -p /datos && chown recibos /datos
USER recibos

EXPOSE 8000
CMD ["uvicorn", "recibos.app:crear_app", "--factory", "--host", "0.0.0.0", "--port", "8000"]
