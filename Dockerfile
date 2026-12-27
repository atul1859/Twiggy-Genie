FROM node:22-slim AS web
WORKDIR /web
COPY frontend/package*.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

FROM python:3.13-slim
WORKDIR /app/backend
COPY backend/requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY backend/ ./
COPY --from=web /web/dist /app/frontend/dist
# One worker: the MCP session manager lives in this process.
CMD ["sh", "-c", "MCP_URL=http://127.0.0.1:${PORT:-8000}/mcp uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
