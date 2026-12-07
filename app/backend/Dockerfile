FROM python:3.12-slim

WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app
RUN mkdir -p /app/uploads

EXPOSE 8000
# 운영 실행. 코드를 고치며 개발할 때는 docker-compose.dev.yml 이 --reload 와 소스 마운트를 덧씌운다
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
