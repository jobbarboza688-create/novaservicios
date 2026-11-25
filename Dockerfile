FROM python:3.14-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 NOVASERVICIOS_DATA_DIR=/data
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd --create-home --uid 1000 nova && mkdir /data && chown nova:nova /data
COPY config ./config
COPY gestion ./gestion
COPY templates ./templates
COPY static ./static
COPY manage.py validar.py ./
USER nova
EXPOSE 8000
CMD ["sh", "-c", "python manage.py migrate --noinput && python manage.py runserver 0.0.0.0:8000 --noreload"]
