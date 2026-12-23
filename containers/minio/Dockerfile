# MinIO stopped publishing community images, so this image is built from the last community release
# on https://github.com/minio/minio/releases. That repository is archived: the version is pinned
# and gets no further updates.
FROM alpine:3.22 AS download

ARG TARGETARCH
ARG MINIO_RELEASE=RELEASE.2025-09-07T16-13-09Z
# Public signing key of MinIO, from Dockerfile.release in the MinIO repository
ARG MINIO_PUBLIC_KEY=RWTx5Zr1tiHQLwG9keckT0c45M3AGeHD6IvimQHpyRywVWGbP1aVSGav

RUN apk add --no-cache curl minisign

RUN set -eu; \
    case "$TARGETARCH" in \
      amd64) checksum=7c5bd8512c6e966455b1d198209358b2d191c77a83ab377c4073281065fb855f ;; \
      arm64) checksum=5c83cd2cf151717ba0243f73e1c7802ff36e272b67144bdd7f1f7d684fd6f03d ;; \
      *) echo "Unsupported architecture: $TARGETARCH" >&2; exit 1 ;; \
    esac; \
    url="https://github.com/minio/minio/releases/download/$MINIO_RELEASE/minio.linux-$TARGETARCH.$MINIO_RELEASE"; \
    curl -fsSL --retry 5 "$url" -o /minio; \
    curl -fsSL --retry 5 "$url.minisig" -o /minio.minisig; \
    echo "$checksum  /minio" | sha256sum -c -; \
    minisign -Vm /minio -x /minio.minisig -P "$MINIO_PUBLIC_KEY"; \
    chmod 755 /minio

FROM alpine:3.22

# curl is used by the health check in docker-compose.yaml
RUN apk add --no-cache ca-certificates curl

COPY --from=download /minio /usr/bin/minio

# Runs as root like the official image did, so data volumes created with that image stay writable
EXPOSE 9000 9001
VOLUME ["/data"]
ENTRYPOINT ["/usr/bin/minio"]
CMD ["server", "/data", "--console-address", ":9001"]
