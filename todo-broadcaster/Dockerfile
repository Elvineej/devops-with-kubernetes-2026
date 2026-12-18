FROM python:3.13-slim
WORKDIR /app
RUN pip install --no-cache-dir "nats-py>=2.6,<3"
COPY broadcaster.py main.py ./
USER 10001
CMD ["python", "-u", "main.py"]
