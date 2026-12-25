FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

COPY requirements.txt .
RUN pip install -r requirements.txt

COPY app ./app
COPY migrations ./migrations
COPY alembic.ini ./

RUN useradd --create-home --uid 10001 sauti && mkdir -p /app/data && chown -R sauti:sauti /app
USER sauti

# The visitor's IP address (website chatbot limits, admin login lockout) is taken from X-Forwarded-For only
# when the request comes from a trusted proxy. These are Docker's private networks, where the HTTPS proxy
# connects from (a proxy container, or a proxy on the host via the Docker gateway). uvicorn reads this
# variable; override it in .env if your proxy connects from elsewhere. Never "*": uvicorn would then take
# whatever address a visitor writes in the header.
ENV FORWARDED_ALLOW_IPS=172.16.0.0/12,192.168.0.0/16

EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=40s CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=4).status == 200 else 1)"
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers"]
