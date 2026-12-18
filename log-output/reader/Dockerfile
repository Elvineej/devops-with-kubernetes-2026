FROM python:3.13-slim
WORKDIR /app
COPY main.py .
ENV PORT=3000
USER 10001
EXPOSE 3000
CMD ["python", "-u", "main.py"]
