# syntax=docker/dockerfile:1
#
# Knowledge-graph answer backend for the Next.js app.
#
# The image builds the Oxigraph store and the retrieval index at build time and
# runs the private KG answer service (POST /api/rag/chat). The runtime calls
# Gemini for question understanding, bounded ReAct decisions, evidence
# selection and wording, so the container needs outbound HTTPS access to
# generativelanguage.googleapis.com. Gemini credentials are supplied only at
# runtime through the kg service environment; they are never baked into the
# image or passed to the Next.js web container.
#
# Build context is this directory, so the Dockerfile can copy requirements.txt
# and the project tree without reaching above the subproject:
#
#   docker build -t taya-kg:local -f knowledge-agent/Dockerfile knowledge-agent
#
# pyoxigraph and pyshacl publish manylinux wheels for linux/amd64 and
# linux/arm64. On another architecture this base image needs a Rust toolchain.

FROM python:3.12-slim AS builder

ENV PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONIOENCODING=utf-8

RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

WORKDIR /app
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY . .
WORKDIR /app/house-a-domain

# Materialise the Oxigraph store and the retrieval index that the service
# expects at boot. kg_store.py build also runs raw SHACL validation on the
# asserted graph before swapping the store, so an invalid dataset fails the
# image build instead of serving wrong answers.
RUN python kg_store.py build \
 && python retrieval.py build


FROM python:3.12-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONIOENCODING=utf-8 \
    APP_HOST=0.0.0.0 \
    APP_PORT=8765

# The service is read-only at request time, so it runs unprivileged. Sessions
# live in the Next.js app, not here.
RUN useradd --create-home --uid 10001 kg

WORKDIR /app
COPY --from=builder /opt/venv /opt/venv
COPY --from=builder /app /app
ENV PATH="/opt/venv/bin:$PATH"

USER kg
EXPOSE 8765

# /api/health opens the store and reads the snapshot manifest, so a missing or
# unreadable runtime fails the check instead of answering with 500s.
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8765/api/health', timeout=4).read()" || exit 1

WORKDIR /app/house-a-domain
ENTRYPOINT ["python", "-u", "app.py"]
CMD ["--host", "0.0.0.0", "--port", "8765"]
