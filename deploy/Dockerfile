# 拾回后端镜像：FastAPI + AI 栈（YOLO 检测 / 语义向量）
FROM python:3.11-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 PIP_NO_CACHE_DIR=1
WORKDIR /app

# 依赖分层安装：阿里云 PyPI 镜像（国内可拉）；ai/requirements 内含 pytorch 官方 cu126 extra 源
COPY backend/requirements.txt /tmp/req-backend.txt
COPY ai/requirements.txt /tmp/req-ai.txt
RUN pip install -i https://mirrors.aliyun.com/pypi/simple/ -r /tmp/req-backend.txt \
 && pip install -i https://mirrors.aliyun.com/pypi/simple/ -r /tmp/req-ai.txt

# 代码：backend/ 与 ai/ 保持同级（service 层动态把项目根加进 sys.path）
COPY backend/ ./backend/
COPY ai/ ./ai/
COPY deploy/ ./deploy/

WORKDIR /app/backend
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
