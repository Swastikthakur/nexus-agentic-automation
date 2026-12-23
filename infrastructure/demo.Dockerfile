FROM node:22-bookworm-slim AS web
WORKDIR /web
COPY apps/web/package*.json ./
RUN npm ci
COPY apps/web .
ENV NEXUS_API_URL=http://127.0.0.1:8000
RUN npm run build
FROM python:3.12-slim
WORKDIR /app
COPY --from=web /usr/local/bin/node /usr/local/bin/node
COPY pyproject.toml .
COPY services services
COPY packages packages
RUN pip install --no-cache-dir .
COPY --from=web /web/.next/standalone /app/web
COPY --from=web /web/.next/static /app/web/.next/static
COPY infrastructure/start-demo.sh /app/start-demo.sh
ENV PYTHONPATH=/app/services/api:/app NEXUS_PUBLIC_DEMO=1 NEXUS_PROVIDER=demo NEXUS_INLINE_WORKER=1 DATABASE_URL=sqlite:////tmp/nexus-demo.db HOSTNAME=0.0.0.0 NODE_ENV=production
EXPOSE 10000
CMD ["bash","/app/start-demo.sh"]
