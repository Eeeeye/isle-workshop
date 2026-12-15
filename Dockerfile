FROM node:24-slim AS web
WORKDIR /build/web
COPY web/package*.json ./
RUN npm ci --ignore-scripts --no-fund --no-audit
COPY web/src/ src/
RUN npm run build

FROM python:3.12-slim AS server
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 PIP_DISABLE_PIP_VERSION_CHECK=1
WORKDIR /studio
COPY requirements.txt .
RUN python -m pip install --no-cache-dir --only-binary=:all: -r requirements.txt && python -m pip check
RUN mkdir /store && chown 10001:10001 /store
COPY --chown=10001:10001 atelier atelier
COPY --chown=10001:10001 config config
COPY --chown=10001:10001 assets assets
COPY --chown=10001:10001 tests/*.py tests/
COPY --chown=10001:10001 tools/*.py tools/
COPY --chown=10001:10001 openapi.json .
COPY --from=web /build/dist/ dist/
USER 10001:10001
CMD ["python","-m","uvicorn","atelier.server:app","--host","0.0.0.0","--port","8080","--no-access-log","--no-proxy-headers"]
