FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
ARG USE_ALIYUN_PIP=
RUN if [ "$USE_ALIYUN_PIP" = "1" ]; then \
      pip install --no-cache-dir -i https://mirrors.aliyun.com/pypi/simple/ -r requirements.txt; \
    else \
      pip install --no-cache-dir -r requirements.txt; \
    fi
COPY app/ ./app/
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
