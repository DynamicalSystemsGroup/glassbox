# THROWAWAY SPIKE (S0/WP7-U1): the skeleton's image, `glassbox-skeleton`. Not the image that ships (S0/WP10 defines that).
# The base is pinned by the digest of its multi-arch index (linux/arm64 first-class), read on 2027-01-01 with
# `docker buildx imagetools inspect debian:bookworm-slim` (a registry manifest read; the image was not pulled). Its
# linux/arm64 manifest is sha256:898b9f95fe67a02cfcc6bf94ad4876c4294e434edc9052e858cb430c2af40ec5.
FROM debian:bookworm-slim@sha256:8fc23199a66929a35c183c2592c022cd5a99f07fd512fc0e1b9cee4b7329fe2c
ARG LEAN_TOOLCHAIN
ARG RUST_TOOLCHAIN=1.92.0
ENV ELAN_HOME=/opt/elan RUSTUP_HOME=/opt/rustup CARGO_HOME=/opt/cargo PATH=/opt/elan/bin:/opt/cargo/bin:$PATH
RUN apt-get update -qq && apt-get install -y -qq --no-install-recommends ca-certificates curl git build-essential procps && rm -rf /var/lib/apt/lists/*
COPY installers.txt install-pinned.sh /opt/pins/
RUN bash /opt/pins/install-pinned.sh uv && bash /opt/pins/install-pinned.sh elan && bash /opt/pins/install-pinned.sh rustup-init
# The Lean toolchain of the repository's lean-toolchain, through elan. Mathlib is NOT in the image: its prebuilt cache is
# fetched into the named volume glassbox-skeleton-mathlib by `run.sh cache-get`.
RUN elan toolchain install "$LEAN_TOOLCHAIN" && elan default "$LEAN_TOOLCHAIN"
# The REPL, pinned by commit (the commit the repository's tag v4.37.0 points at, read from the GitHub tags API), cloned and
# built inside the image with the toolchain above. Built in the container only.
ARG REPL_COMMIT=a82fa1a9e4bbfb669e9d2c36dab876dd0aa68b68
RUN git clone https://github.com/leanprover-community/repl /opt/repl && cd /opt/repl && git checkout "$REPL_COMMIT" && lake build
WORKDIR /work
