FROM python:3.14-alpine

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# tcpping is pinned: update both values together
ARG TCPPING_COMMIT=e0425d7bea816c8a6227e514ba80233685a856b2
ARG TCPPING_SHA256=44dbd62e35bcedd90157e89af2c404f6987abe864ba734dd14e2bf1e3d7db6b8

COPY requirements.txt .
RUN apk add --no-cache \
        ca-certificates \
        curl \
        fping \
        knot-utils \
        mtr \
        traceroute \
    && curl -fsSL https://raw.githubusercontent.com/deajan/tcpping/${TCPPING_COMMIT}/tcpping -o /usr/local/bin/tcpping \
    && echo "${TCPPING_SHA256}  /usr/local/bin/tcpping" | sha256sum -c - \
    && chmod 755 /usr/local/bin/tcpping \
    && pip install --no-cache-dir -r requirements.txt

COPY monitor.py ./
COPY monitoring ./monitoring

ENTRYPOINT ["python", "monitor.py", "--config", "/app/config.yaml"]
