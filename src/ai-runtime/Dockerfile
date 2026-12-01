# Implements: architecture/reference/agents/platform-it-expert-agent.md Skill 17
# Constitutional basis: C-059 (Implementation Traceability)
FROM python:3.12-slim-bookworm@sha256:392307d22300de8b5986851a12d9176dfc0fc073e65bf6523ebd7dcbeb23564e AS dependencies
ARG SECURITY_REFRESH=local
WORKDIR /install
COPY src/ai-runtime/requirements.txt .
RUN test -n "$SECURITY_REFRESH" \
	&& pip install --no-cache-dir --prefix=/install/packages -r requirements.txt

FROM python:3.12-slim-bookworm@sha256:392307d22300de8b5986851a12d9176dfc0fc073e65bf6523ebd7dcbeb23564e
ARG SECURITY_REFRESH=local
RUN test -n "$SECURITY_REFRESH" \
	&& apt-get update \
	&& apt-get upgrade --yes \
	&& rm -rf /var/lib/apt/lists/* \
	&& groupadd --system waooaw \
	&& useradd --system --gid waooaw waooaw
WORKDIR /app
COPY --from=dependencies /install/packages /usr/local
COPY --chown=waooaw:waooaw src/ai-runtime/ .
COPY --chown=waooaw:waooaw src/trust-layer/ctg/governed_inference.py ./ctg/governed_inference.py
# AIR_CONVERSATION_TOKENIZER_DIRECTORY names this directory. Hosted bindings read no tokenizer file and the institutional
# socket is unavailable, so it is deliberately empty; WC-134 requires a real tokenizer artifact before one is added.
RUN install -d -o waooaw -g waooaw -m 0555 /app/tokenizers
USER waooaw
RUN python -c "import main"
EXPOSE 5004 5444
CMD ["python", "entrypoint.py"]
