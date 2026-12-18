# Implements: architecture/reference/components/dma-employment-conformance-work-component.md §17, §20
# Constitutional basis: C-035, C-059, C-071, C-079
# Implements: adr/ADR-059-employment-channel-trust-boundary-and-trial-conversation.md section A.1 and A.7 (plain port 8443, private mutual-TLS port 8444)

FROM python:3.12-alpine@sha256:4c47124a8391cb7a9f571164147d154777cf012a4ece5f86097130d7a4478111

ARG SECURITY_REFRESH=local
RUN test -n "$SECURITY_REFRESH" \
    && apk upgrade --no-cache \
    && addgroup -S adapter && adduser -S -G adapter -h /app adapter \
    && pip install --no-cache-dir fastapi==0.135.1 uvicorn==0.34.0 cryptography==50.0.0

WORKDIR /app
COPY --chown=adapter:adapter agent-adapters/runtime_contract/ /app/runtime_contract/
COPY --chown=adapter:adapter digital-marketing-agent/digital_marketing/ /app/digital_marketing/
COPY --chown=adapter:adapter digital-marketing-agent/contracts/ /app/contracts/
# The page-reading worker (WC220-R067) ships in this image and runs as its own Container App with another start command
# (python /app/safe_fetch_worker/main.py), in its own isolated network. It holds no secret and reads no file of the adapter.
COPY --chown=adapter:adapter safe-fetch-worker/fetch_auth.py safe-fetch-worker/fetch_app.py safe-fetch-worker/safe_fetch.py safe-fetch-worker/hostile_screen.py safe-fetch-worker/main.py /app/safe_fetch_worker/

USER adapter
EXPOSE 8443 8444
CMD ["python", "-m", "digital_marketing.entrypoint"]