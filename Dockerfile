# Контейнер для запуску всього набору з Allure-результатами:
#   docker build -t qa-ai-project .
#   docker run --rm -v "$PWD/allure-results:/app/allure-results" qa-ai-project
FROM python:3.12-slim

RUN apt-get update && apt-get install -y --no-install-recommends chromium chromium-driver \
    && rm -rf /var/lib/apt/lists/*
ENV CHROMEDRIVER_PATH=/usr/bin/chromedriver HEADLESS=1 PYTHONDONTWRITEBYTECODE=1

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .

CMD ["sh", "-c", "pytest --alluredir=allure-results; behave -f allure_behave.formatter:AllureFormatter -o allure-results features"]
