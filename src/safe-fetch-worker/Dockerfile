# Implements: architecture/reference/components/dma-group-c-observation-build-pack.md §7 and §9
# Implements: architecture/reference/components/dma-mesh-platform-architect-2026-12-10.md §4.1 (one image, no secret, non-root)
# Constitutional basis: C-041, C-062, C-063
# The build context is src/, as for the other images. The image holds no secret and no credential of any kind.

FROM python:3.12-alpine@sha256:4c47124a8391cb7a9f571164147d154777cf012a4ece5f86097130d7a4478111

ARG SECURITY_REFRESH=local
RUN test -n "$SECURITY_REFRESH" \
    && apk upgrade --no-cache \
    && addgroup -S fetcher && adduser -S -G fetcher -h /app fetcher \
    && pip install --no-cache-dir fastapi==0.135.1 uvicorn==0.34.0 cryptography==50.0.0

WORKDIR /app
COPY --chown=fetcher:fetcher safe-fetch-worker/fetch_auth.py safe-fetch-worker/fetch_app.py safe-fetch-worker/safe_fetch.py safe-fetch-worker/hostile_screen.py safe-fetch-worker/main.py /app/

USER fetcher
EXPOSE 8080
CMD ["python", "main.py"]
