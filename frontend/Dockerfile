# =============================================================================
# 前端 Dockerfile - Next.js 多阶段构建
# 基础镜像: node:20-alpine (Alpine 版本体积最小)
# 使用方式:
#   开发环境: docker build --target deps -t enterprise-kg-frontend:dev .
#   生产环境: docker build --target runner -t enterprise-kg-frontend:latest .
# =============================================================================

# ----------------------------------------
# 阶段 1: 基础阶段
# ----------------------------------------
FROM node:20-alpine AS base

# 设置工作目录
WORKDIR /app

# ----------------------------------------
# 阶段 2: 依赖安装阶段
# ----------------------------------------
FROM base AS deps

# 复制依赖配置文件（利用 Docker 缓存层）
COPY package.json package-lock.json ./

# 安装生产依赖
RUN npm ci --only=production

# 复制所有依赖（含 devDependencies，后续构建需要 TypeScript）
COPY package.json package-lock.json ./
RUN npm ci

# ----------------------------------------
# 阶段 3: 构建阶段
# ----------------------------------------
FROM base AS builder

# 从 deps 阶段复制 node_modules
COPY --from=deps /app/node_modules ./node_modules

# 复制源代码和配置文件
COPY . .

# 设置生产环境变量
ENV NODE_ENV=production
ENV NEXT_TELEMETRY_DISABLED=1

# 构建 Next.js 应用
RUN npm run build

# ----------------------------------------
# 阶段 4: 运行阶段（最终镜像）
# ----------------------------------------
FROM base AS runner

# 设置生产环境
ENV NODE_ENV=production
ENV NEXT_TELEMETRY_DISABLED=1

# 创建非 root 用户
RUN addgroup --system --gid 1001 nodejs
RUN adduser --system --uid 1001 nextjs

# 从构建阶段复制构建产物
COPY --from=builder /app/.next ./.next
COPY --from=builder /app/public ./public
COPY --from=builder /app/node_modules ./node_modules
COPY --from=builder /app/package.json ./package.json
COPY --from=builder /app/scripts ./scripts
COPY --from=builder /app/next.config.mjs ./next.config.mjs

# 设置目录权限
RUN chown -R nextjs:nodejs /app

# 切换到非 root 用户
USER nextjs

# 暴露端口
EXPOSE 3000

# 健康检查
HEALTHCHECK --interval=30s --timeout=10s --start-period=30s --retries=3 \
    CMD wget --no-verbose --tries=1 --spider http://localhost:3000 || exit 1

# 生产启动
CMD ["npm", "run", "start"]
