FROM python:3.13-slim
WORKDIR /app
COPY backend.py main.py ./
ENV PORT=3000
USER 10001
EXPOSE 3000
CMD ["python", "-u", "main.py"]
