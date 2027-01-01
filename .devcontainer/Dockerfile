FROM ubuntu:24.04

ENV DEBIAN_FRONTEND=noninteractive

# System packages required by the project.
# Python 3.12 from Ubuntu 24.04 satisfies the "Python 3.11+" requirement.
RUN apt-get update && apt-get install -y --no-install-recommends \
    bash \
    ca-certificates \
    coreutils \
    curl \
    dpkg-dev \
    e2fsprogs \
    g++ \
    gcc \
    git \
    jq \
    libc6-dev \
    make \
    python3 \
    python3-pip \
    python3-venv \
    tar \
    unzip \
    xz-utils \
    && rm -rf /var/lib/apt/lists/*

# Install PyYAML for tests/workflow.py
RUN pip3 install --break-system-packages pyyaml

# Install actionlint for workflow validation (pinned version, same as CI docs)
RUN ARCH=$(dpkg --print-architecture) \
    && curl -fsSL "https://github.com/rhysd/actionlint/releases/download/v1.7.12/actionlint_1.7.12_linux_${ARCH}.tar.gz" \
    | tar -xz -C /usr/local/bin actionlint \
    && chmod +x /usr/local/bin/actionlint

# Pre-download and extract pinned Debian packages.
# Same packages and SHA-256 hashes as tools/deps.sh.
ENV T1D1_DEPS_ROOT=/opt/t1d1-deps/root
ENV T1D1_DEPS_CACHE=/opt/t1d1-deps/cache

RUN mkdir -p "${T1D1_DEPS_CACHE}" "${T1D1_DEPS_ROOT}"

RUN cd "${T1D1_DEPS_CACHE}" \
    && curl --fail --silent --show-error --retry 3 \
        "https://deb.debian.org/debian/pool/main/a/android-platform-tools/mkbootimg_34.0.5-12_all.deb" \
        -o mkbootimg_34.0.5-12_all.deb \
    && echo "46ab857742482bfc9ad7ac9003f4fd099d594a2102ae7e5b6749325337855572  mkbootimg_34.0.5-12_all.deb" | sha256sum --check - \
    && curl --fail --silent --show-error --retry 3 \
        "https://deb.debian.org/debian/pool/main/l/lz4/lz4_1.10.0-4_amd64.deb" \
        -o lz4_1.10.0-4_amd64.deb \
    && echo "46462967f67af3084e2f051b3c7d1e797ac4d7a829b2d9b6259e2fc1f33b5063  lz4_1.10.0-4_amd64.deb" | sha256sum --check - \
    && curl --fail --silent --show-error --retry 3 \
        "https://deb.debian.org/debian/pool/main/l/lz4/liblz4-1_1.10.0-4_amd64.deb" \
        -o liblz4-1_1.10.0-4_amd64.deb \
    && echo "c31ec4c7c82755a38b2f3fe066fc0c5518cc91a601a268fbcd19bdacb1f22e1e  liblz4-1_1.10.0-4_amd64.deb" | sha256sum --check - \
    && dpkg-deb -x mkbootimg_34.0.5-12_all.deb "${T1D1_DEPS_ROOT}" \
    && dpkg-deb -x lz4_1.10.0-4_amd64.deb "${T1D1_DEPS_ROOT}" \
    && dpkg-deb -x liblz4-1_1.10.0-4_amd64.deb "${T1D1_DEPS_ROOT}"

# Make tools available on PATH and set library path.
# These are also set in devcontainer.json remoteEnv for editor terminals.
ENV PATH="${T1D1_DEPS_ROOT}/usr/bin:${PATH}"
ENV LD_LIBRARY_PATH="${T1D1_DEPS_ROOT}/usr/lib/x86_64-linux-gnu"

# Create a non-root user for devcontainer.
# Codespaces and VS Code expect a non-root user named 'vscode'.
ARG USERNAME=vscode
ARG USER_UID=1000
ARG USER_GID=$USER_UID

# Ubuntu 24.04 may already ship an ubuntu user with UID/GID 1000.
RUN if [ "$(id -u ubuntu 2>/dev/null)" = "$USER_UID" ] && [ "$(id -g ubuntu)" = "$USER_GID" ]; then \
        groupmod --new-name "$USERNAME" ubuntu && \
        usermod --login "$USERNAME" --home "/home/$USERNAME" --move-home ubuntu; \
    else \
        groupadd --gid "$USER_GID" "$USERNAME" && \
        useradd --uid "$USER_UID" --gid "$USER_GID" -m -s /bin/bash "$USERNAME"; \
    fi \
    && apt-get update && apt-get install -y --no-install-recommends sudo \
    && echo $USERNAME ALL=\(root\) NOPASSWD:ALL > /etc/sudoers.d/$USERNAME \
    && chmod 0440 /etc/sudoers.d/$USERNAME \
    && rm -rf /var/lib/apt/lists/*

USER $USERNAME
WORKDIR /workspace
