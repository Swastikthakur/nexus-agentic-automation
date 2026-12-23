FROM python:3.12-slim
WORKDIR /app
COPY pyproject.toml .
COPY packages packages
COPY services services
COPY infrastructure infrastructure
RUN pip install --no-cache-dir .
ENV PYTHONPATH=/app/services/api:/app
EXPOSE 8000
CMD ["uvicorn","nexus.main:app","--host","0.0.0.0","--port","8000"]
