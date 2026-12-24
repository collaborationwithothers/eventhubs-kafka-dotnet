# Image for scripts/mac-checks.sh: linux/arm64 with the tools hosted CI uses.
# The build context holds only this file, install-tools.sh and command.py.
# Every download is checked against a SHA-256 before use (docs/engineering/mac-checks.md).
# Base: mcr.microsoft.com/dotnet/sdk 10.0.402, the SDK of global.json.
FROM mcr.microsoft.com/dotnet/sdk@sha256:747cbade5bfd918a175ac32f8f1d931edec2c7d0d5397a3de72eaef1ac1f66d2

# CPython 3.12.3, the version on the hosted ubuntu-24.04 runner. It replaces /usr/bin/python3,
# because some tests run scripts whose first line names that path.
RUN curl --fail --silent --show-error --location --output /tmp/python.tar.gz \
        https://github.com/astral-sh/python-build-standalone/releases/download/20240415/cpython-3.12.3%2B20240415-aarch64-unknown-linux-gnu-install_only.tar.gz \
    && echo "ec8126de97945e629cca9aedc80a29c4ae2992c9d69f2655e27ae73906ba187d  /tmp/python.tar.gz" | sha256sum --check --strict \
    && tar -xzf /tmp/python.tar.gz -C /opt \
    && ln -sf /opt/python/bin/python3 /usr/bin/python3 \
    && rm /tmp/python.tar.gz

RUN curl --fail --silent --show-error --location --output /tmp/jq \
        https://github.com/jqlang/jq/releases/download/jq-1.7.1/jq-linux-arm64 \
    && echo "4dd2d8a0661df0b22f1bb9a1f9830f06b6f3b8f7d91211a1ef5d7c4f06a8b4a5  /tmp/jq" | sha256sum --check --strict \
    && install -m 755 /tmp/jq /usr/local/bin/jq \
    && rm /tmp/jq

# The TFLint azurerm plugin of .tflint.hcl, so `tflint --init` needs no GitHub API call or token.
RUN curl --fail --silent --show-error --location --output /tmp/tflint-azurerm.zip \
        https://github.com/terraform-linters/tflint-ruleset-azurerm/releases/download/v0.32.0/tflint-ruleset-azurerm_linux_arm64.zip \
    && echo "70510c58a2d550c548645c42a5ff8acc93940a7dd9ce18a5de207c326f5f3cd3  /tmp/tflint-azurerm.zip" | sha256sum --check --strict \
    && plugin=/opt/tflint-plugins/github.com/terraform-linters/tflint-ruleset-azurerm/0.32.0 \
    && /usr/bin/python3 -m zipfile -e /tmp/tflint-azurerm.zip "$plugin" \
    && chmod 755 "$plugin/tflint-ruleset-azurerm" \
    && rm /tmp/tflint-azurerm.zip

# The tools and PyYAML that hosted CI installs, with their pins and checks.
COPY infra/scripts/lifecycle/install-tools.sh infra/scripts/lifecycle/command.py /opt/installer/
RUN /opt/python/bin/python3 -c 'import sys; assert sys.version_info[:3] == (3, 12, 3)' \
    && PATH="/opt/python/bin:$PATH" bash /opt/installer/install-tools.sh /opt/tools ci \
    && chmod -R a+rX /opt/tools

RUN useradd --create-home --shell /bin/bash check
ENV PARCHWELL_TOOLS_DIRECTORY=/opt/tools \
    TFLINT_PLUGIN_DIR=/opt/tflint-plugins \
    PATH="/opt/tools/venv/bin:/opt/tools:/opt/python/bin:$PATH"
USER check
WORKDIR /home/check
