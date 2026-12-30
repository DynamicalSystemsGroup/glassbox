# THROWAWAY SPIKE image: Lean v4.37.0 + REPL + uv, to inspect proof structure.
FROM debian:bookworm-slim
RUN apt-get update && apt-get install -y --no-install-recommends curl git ca-certificates && rm -rf /var/lib/apt/lists/*
COPY --from=ghcr.io/astral-sh/uv:0.9.18 /uv /uvx /bin/
ENV ELAN_HOME=/opt/elan PATH=/opt/elan/bin:$PATH
RUN curl -sSfL https://raw.githubusercontent.com/leanprover/elan/master/elan-init.sh | sh -s -- -y --no-modify-path --default-toolchain leanprover/lean4:v4.37.0
RUN git clone --depth 1 --branch v4.37.0 https://github.com/leanprover-community/repl /opt/repl && cd /opt/repl && lake build
WORKDIR /work
