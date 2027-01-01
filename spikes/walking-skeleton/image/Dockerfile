# THROWAWAY SPIKE (S0/WP7-U1): the skeleton's image, `glassbox-skeleton`. Not the image that ships (S0/WP10 defines that).
# The base is pinned by the digest of its multi-arch index (linux/arm64 first-class). The digest below is a PLACEHOLDER
# until it is fetched with the ACE's approval; `run.sh env-check` and `run.sh image-build` refuse it.
FROM debian:bookworm-slim@sha256:PLACEHOLDER-DIGEST-NEEDS-REGISTRY-MANIFEST-FETCH
ARG LEAN_TOOLCHAIN
ARG RUST_TOOLCHAIN=1.92.0
ENV ELAN_HOME=/opt/elan RUSTUP_HOME=/opt/rustup CARGO_HOME=/opt/cargo PATH=/opt/elan/bin:/opt/cargo/bin:$PATH
RUN apt-get update -qq && apt-get install -y -qq --no-install-recommends ca-certificates curl git build-essential procps && rm -rf /var/lib/apt/lists/*
COPY installers.txt install-pinned.sh /opt/pins/
RUN sh /opt/pins/install-pinned.sh uv && sh /opt/pins/install-pinned.sh elan && sh /opt/pins/install-pinned.sh rustup-init
# The Lean toolchain of the repository's lean-toolchain, through elan. Mathlib is NOT in the image: its prebuilt cache is
# fetched into the named volume glassbox-skeleton-mathlib by `run.sh cache-get`.
RUN elan toolchain install "$LEAN_TOOLCHAIN" && elan default "$LEAN_TOOLCHAIN"
WORKDIR /work
