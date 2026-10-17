# Una sola imagen para los tres nodos; el rol lo decide la variable NODO.
FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
WORKDIR /app
COPY nodo/requirements.txt .
RUN pip install -r requirements.txt
COPY nodo ./nodo
USER nobody
CMD ["sh", "-c", "uvicorn nodo.app:app --host 0.0.0.0 --port ${PUERTO:-3000} --log-level warning"]
