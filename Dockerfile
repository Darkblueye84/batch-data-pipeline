FROM python:3.12-slim
WORKDIR /app
ENV PYTHONUNBUFFERED=1
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY pipeline ./pipeline
COPY config ./config
COPY samples ./samples
ENTRYPOINT ["python", "-m", "pipeline.run"]
CMD ["--input", "samples/events.csv", "--output", "/data/out", "--report", "/data/report.json"]