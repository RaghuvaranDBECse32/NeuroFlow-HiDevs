FROM python:3.12-slim
WORKDIR /app
COPY backend/requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r requirements.txt && useradd -m appuser && mkdir /data && chown appuser /data
COPY backend /app/backend
COPY frontend /app/frontend
USER appuser
ENV NEUROFLOW_DB=/data/neuroflow.db
EXPOSE 8000
CMD ["uvicorn","backend.main:app","--host","0.0.0.0","--port","8000"]
