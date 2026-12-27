# Self-contained single-container deployment for BachatSetu (बचत-सेतु)
# Bundles Apache-2.0 Samyama Graph v1.18.0 (pure-Rust HNSW + CSR engine) + FastAPI (:7860)
# + official `sarvamai` SDK + local multilingual-e5-small CPU encoder bridge.
FROM ghcr.io/samyama-ai/samyama-graph:1.18.0 AS samyama_engine

FROM python:3.12-slim-bookworm

COPY --from=samyama_engine /usr/local/bin/samyama /usr/local/bin/samyama

RUN useradd -m -u 1000 user
WORKDIR /app

COPY requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir --extra-index-url https://download.pytorch.org/whl/cpu torch==2.6.0+cpu && \
    pip install --no-cache-dir -r /app/requirements.txt

RUN mkdir -p /app/e5_small_model && \
    python3 -c "from transformers import AutoTokenizer, AutoModel; AutoTokenizer.from_pretrained('intfloat/multilingual-e5-small').save_pretrained('/app/e5_small_model'); AutoModel.from_pretrained('intfloat/multilingual-e5-small').save_pretrained('/app/e5_small_model')" && \
    rm -rf /root/.cache/huggingface && \
    chown -R user:user /app/e5_small_model

COPY --chown=user:user app.py README.md LICENSE .env.example /app/
COPY --chown=user:user bachatsetu /app/bachatsetu
COPY --chown=user:user cowork /app/cowork
COPY --chown=user:user docs /app/docs
COPY --chown=user:user data /app/data
COPY --chown=user:user evaluation /app/evaluation
COPY --chown=user:user extra /app/extra
COPY --chown=user:user scripts /app/scripts
COPY --chown=user:user tests /app/tests
RUN chmod +x /app/scripts/*.sh

USER user
ENV PORT=7860 \
    BACHATSETU_LOCAL_MODEL_DIR=/app/e5_small_model \
    TRANSFORMERS_OFFLINE=1 \
    BACHATSETU_RUNTIME_DIR=/tmp/bachatsetu_runtime \
    BACHATSETU_SAMYAMA_URL=http://127.0.0.1:8080

EXPOSE 7860
CMD ["/app/scripts/docker_entrypoint.sh"]
