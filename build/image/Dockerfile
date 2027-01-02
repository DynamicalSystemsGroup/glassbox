# The product image (S0/WP26-U6): Lean and nothing else. Tag `glassbox-lean:v4.37.0` (build/README.md).
#
#   docker build --build-arg LEAN_TOOLCHAIN="$(cat lean-toolchain)" -t glassbox-lean:v4.37.0 build/image
#
# The base is pinned by the digest of its multi-arch index (linux/arm64 and linux/amd64), read on 2027-01-01 with
# `docker buildx imagetools inspect debian:bookworm-slim`; the same value is in build/pins.md.
#
# The final stage (`product`) has no Python, no uv, no bubblewrap, no git, no compiler and no package installs: it is
# the base, a non-root user, and the Lean toolchain. Mathlib is not in it: the cache is a volume, mounted read-only at
# run time at /cache (build/README.md). The stage `fill` is the one that fetches the cache; it is not shipped.
FROM debian:bookworm-slim@sha256:8fc23199a66929a35c183c2592c022cd5a99f07fd512fc0e1b9cee4b7329fe2c AS base

# toolchain: the Lean release archive of the repository's lean-toolchain, fetched by URL and checked against the sha256
# pinned per architecture in installers.txt before it is extracted to /opt/lean. No elan: the version comes from the
# build argument and must have a pin line, or the build stops.
FROM base AS toolchain
ARG LEAN_TOOLCHAIN
RUN test -n "$LEAN_TOOLCHAIN" || { echo "pass --build-arg LEAN_TOOLCHAIN=\"\$(cat lean-toolchain)\"" >&2; exit 1; }
RUN apt-get update -qq && apt-get install -y -qq --no-install-recommends ca-certificates curl zstd && rm -rf /var/lib/apt/lists/*
COPY installers.txt install-pinned.sh /opt/pins/
RUN bash /opt/pins/install-pinned.sh lean "${LEAN_TOOLCHAIN##*:v}" && /opt/lean/bin/lean --version

# fill: what the cache procedure runs (build/README.md). Lake needs git to resolve the packages and curl to fetch.
FROM toolchain AS fill
RUN apt-get update -qq && apt-get install -y -qq --no-install-recommends git && rm -rf /var/lib/apt/lists/*
ENV PATH=/opt/lean/bin:/usr/local/bin:/usr/bin:/bin

# product: the last stage, so a plain `docker build` makes it.
FROM base AS product
RUN useradd --uid 10001 --no-create-home --shell /usr/sbin/nologin glassbox
COPY --from=toolchain /opt/lean /opt/lean
ENV PATH=/opt/lean/bin:/usr/local/bin:/usr/bin:/bin
USER glassbox
WORKDIR /work
