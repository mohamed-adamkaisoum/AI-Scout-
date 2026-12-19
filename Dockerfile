FROM node:24-slim AS frontend
WORKDIR /web
COPY web/package*.json ./
RUN npm ci --no-audit --no-fund
COPY web/ ./
RUN npm run build

FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends curl && rm -rf /var/lib/apt/lists/*
COPY requirements-deploy.txt .
RUN pip install --no-cache-dir -r requirements-deploy.txt
RUN useradd -m scout && mkdir .scout && chown scout:scout .scout
COPY accounts.py production.py api.py inference.py web_api.py scouting.py football_service.py football_updates.py club_confirmations.json ./
COPY --from=frontend /web/dist ./dist
USER scout
EXPOSE 8080
CMD ["uvicorn", "production:app", "--host", "0.0.0.0", "--port", "8080", "--no-access-log"]
