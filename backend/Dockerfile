FROM python:3.13-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY requirements*.txt ./
RUN pip install --no-cache-dir -r requirements-container.txt && pip check
RUN pip install --no-cache-dir prometheus-client==0.23.1 && pip check
RUN useradd -u 10001 -m gashto && mkdir staticfiles media && chown gashto staticfiles media
COPY core/ ./
USER gashto
CMD ["gunicorn","core.wsgi:application","--bind","0.0.0.0:8000","--workers","2","--timeout","60"]
