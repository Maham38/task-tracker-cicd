FROM python:3.11-slim
# Headless Chromium + matching ChromeDriver from Debian
RUN apt-get update \
    && apt-get install -y --no-install-recommends chromium chromium-driver \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /tests
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
ENV APP_URL=http://task-app:5000
CMD ["pytest", "-v", "-p", "no:cacheprovider", "--junitxml=reports/report.xml"]
