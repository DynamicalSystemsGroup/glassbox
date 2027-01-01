# THROWAWAY SPIKE FIXTURE (S0/WP7): a tree that passes env-check --static. Its digest and hashes are made up (well formed, not real).
FROM debian:bookworm-slim@sha256:0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef
COPY installers.txt install-pinned.sh /opt/pins/
RUN sh /opt/pins/install-pinned.sh elan
