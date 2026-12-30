# Spike 4 (throwaway): the spike image plus a Rust toolchain, to drive Lean from Rust.
FROM glassbox-spike
RUN apt-get update -qq && apt-get install -y -qq curl build-essential >/dev/null && rm -rf /var/lib/apt/lists/*
RUN curl -sSf https://sh.rustup.rs | sh -s -- -y --profile minimal --default-toolchain 1.92.0 >/dev/null
ENV PATH=/root/.cargo/bin:/opt/elan/bin:$PATH
