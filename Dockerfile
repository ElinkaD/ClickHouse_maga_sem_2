FROM python:3.12-slim

WORKDIR /srv
RUN pip install --no-cache-dir confluent-kafka==2.6.1
COPY app /srv/app

CMD ["python", "-m", "app.server"]
