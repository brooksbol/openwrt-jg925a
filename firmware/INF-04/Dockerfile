FROM ubuntu@sha256:168a88cc61bdd95c8f871e3903d4e0a525e340c2b28a70dadd6d1503ecc7c391
ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential ca-certificates cpio curl file flex bison gawk gettext git \
    libncurses-dev libssl-dev python3 python3-setuptools python3-pyelftools \
    rsync unzip wget zlib1g-dev zstd xz-utils patch perl libelf-dev qemu-user \
    && rm -rf /var/lib/apt/lists/* \
    && useradd -m -u 1001 builder
RUN mkdir -p /work && chown 1001:1001 /work && useradd -m -u 501 -U privatebuilder
USER builder
WORKDIR /work
