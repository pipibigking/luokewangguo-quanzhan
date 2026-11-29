# ---------- 前端构建 ----------
FROM node:20-alpine AS web

WORKDIR /app/frontend

COPY frontend/package.json frontend/package-lock.json* ./
RUN if [ -f package-lock.json ]; then npm ci; else npm install; fi

COPY frontend/ ./
RUN npm run build

# ---------- 后端运行 ----------
FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    TZ=Asia/Shanghai

WORKDIR /app

COPY backend/requirements.txt /app/backend/requirements.txt
RUN pip install --no-cache-dir -r /app/backend/requirements.txt

COPY backend/ /app/backend/
COPY images/ /app/images/
COPY --from=web /app/frontend/dist /app/frontend/dist

# 云托管会注入 PORT（默认 80），与服务监听端口保持一致
ENV PORT=80
EXPOSE 80

# 初始化失败也要启动服务：完整报错会打进启动日志，同时避免健康检查因进程退出而失败
CMD ["sh", "-c", "cd /app/backend && (python bootstrap.py || echo '[bootstrap] 初始化失败，见上方报错，继续启动服务') && exec uvicorn main:app --host 0.0.0.0 --port ${PORT:-80}"]
