FROM python:3.13-slim
WORKDIR /app
RUN pip install --no-cache-dir "psycopg[binary]>=3.2,<4"
COPY store.py events.py main.py ./
ENV PORT=3000
USER 10001
EXPOSE 3000
CMD ["python", "-u", "main.py"]
