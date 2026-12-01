# syntax=docker/dockerfile:1
#
# Official image: a distroless runtime with glibc and nothing else (no shell,
# no package manager, no OpenSSL; TLS is rustls). Base images are pinned by
# digest and bumped by Dependabot.

FROM rust:1-trixie@sha256:a089a104fd16213868771886c1975112d67643045402da01cdce676090f1bd44 AS build
ARG CARGO_AUDITABLE_VERSION=0.7.8
ARG TARGETARCH
RUN --mount=type=cache,target=/usr/local/cargo/registry \
    cargo install --locked cargo-auditable --version "${CARGO_AUDITABLE_VERSION}"
WORKDIR /src
COPY . .
# `cargo auditable` embeds the dependency list in the binary, so scanners
# (Trivy, Grype) report advisories of the crates compiled into it.
# Symbols are stripped: 7 MB smaller, no effect on speed.
RUN --mount=type=cache,target=/usr/local/cargo/registry \
    --mount=type=cache,target=/src/target,id=guaramq-target-${TARGETARCH} \
    CARGO_PROFILE_RELEASE_STRIP=symbols cargo auditable build --release --locked --bin guaramq \
    && mkdir -p /out/bin "/out/lib/$(uname -m)-linux-gnu" \
    && cp target/release/guaramq /out/bin/ \
    && cp "/usr/lib/$(uname -m)-linux-gnu/libgcc_s.so.1" "/out/lib/$(uname -m)-linux-gnu/"

# `docker buildx build --target binary --output type=local,dest=out .`
# extracts the binary (used for the GitHub Release assets).
FROM scratch AS binary
COPY --from=build /out/bin/guaramq /guaramq

FROM gcr.io/distroless/base-nossl-debian13:nonroot@sha256:4006ac92504be607b70de01d1f64f38288c69fcd8faa820f6d3aed266ea32ac5
# base-nossl has glibc but not libgcc_s, which Rust needs for unwinding.
COPY --from=build /out/lib/ /usr/lib/
COPY --from=build /out/bin/guaramq /usr/local/bin/guaramq
ENV GUARAMQ_DATA_DIR=/data
WORKDIR /data
EXPOSE 5672 5671 8080 9090
VOLUME ["/data"]
# The broker raises its soft RLIMIT_NOFILE to the hard limit at start; the
# hard limit comes from the container runtime.
ENTRYPOINT ["/usr/local/bin/guaramq"]
