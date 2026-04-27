# =============================================================================
# 后端 Dockerfile - FastAPI 多阶段构建
# 基础镜像: python:3.11-slim (体积小，安全性高)
# 使用方式:
#   开发环境: docker build --target development -t enterprise-kg-backend:dev .
#   生产环境: docker build --target production -t enterprise-kg-backend:latest .
# =============================================================================

# ----------------------------------------
# 阶段 1: 基础阶段 - Python 运行时
# ----------------------------------------
FROM python:3.11-slim AS base

# 防止 Python 生成 .pyc 文件
ENV PYTHONDONTWRITEBYTECODE=1
# 关闭输出缓冲，便于日志实时查看
ENV PYTHONUNBUFFERED=1

# 设置工作目录
WORKDIR /app

# ----------------------------------------
# 阶段 2: 依赖安装阶段
# ----------------------------------------
FROM base AS python-deps

# 安装编译依赖（psycopg2, uvicorn 等需要 C 扩展的包）
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# 先复制 requirements.txt 以利用 Docker 缓存层
COPY requirements.txt .

# 安装 Python 依赖到全局 site-packages
RUN pip install --no-cache-dir -r requirements.txt

# ----------------------------------------
# 阶段 3: 开发环境
# ----------------------------------------
FROM python-deps AS development

# 安装开发用依赖（热重载、调试工具）
RUN pip install --no-cache-dir pytest pytest-watch

# 复制应用代码
COPY . .

# 暴露开发服务器端口
EXPOSE 8000

# 开发模式下启动（启用热重载）
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]

# ----------------------------------------
# 阶段 4: 生产环境（最终镜像）
# ----------------------------------------
FROM base AS production

# 从依赖阶段复制已安装的 Python 包
COPY --from=python-deps /usr/local/lib/python3.11/site-packages /usr/local/lib/python3.11/site-packages
COPY --from=python-deps /usr/local/bin /usr/local/bin

# 创建非 root 用户以提升安全性
RUN addgroup --system appgroup && adduser --system --ingroup appgroup appuser

# 创建存储目录并设置权限
RUN mkdir -p /app/storage && chown -R appuser:appgroup /app

# 切换到非 root 用户
USER appuser

# 复制应用代码（不包含 .dockerignore 中排除的文件）
COPY --chown=appuser:appgroup . .

# 暴露生产端口
EXPOSE 8000

# 健康检查 - 确保服务正常运行
HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/api/v1/health')" || exit 1

# 生产启动命令（多 worker 提升并发性能）
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "4"]
