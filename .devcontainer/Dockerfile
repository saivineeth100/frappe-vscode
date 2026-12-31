# Frappe Bench Dev Container & CI E2E Runtime (Debian 13 / trixie)
# Extends docker.io/frappe/bench:latest with headless VS Code / Electron runtime
# libraries so Extension Host E2E tests (`xvfb-run -a npm run test:e2e`) run
# identically inside local Dev Containers and GitHub Actions CI.
FROM docker.io/frappe/bench:latest

USER root

RUN apt-get update && apt-get install -y --no-install-recommends \
    xvfb \
    xauth \
    libnss3 \
    libdrm2 \
    libgbm1 \
    libxkbcommon0 \
    libxcomposite1 \
    libxdamage1 \
    libxfixes3 \
    libxrandr2 \
    libxshmfence1 \
    libgtk-3-0 \
    libatk1.0-0 \
    libatk-bridge2.0-0 \
    libcups2 \
    libasound2t64 \
    libsecret-1-0 \
    dbus-x11 \
    && rm -rf /var/lib/apt/lists/*

USER frappe

# Resolve `python`, `nox`, and `pytest` from the isolated extension dev venv
# (mounted on the `dev-venv` volume at /workspace/frappe-vscode/.venv) while
# keeping `bench` and `node` on PATH and leaving VIRTUAL_ENV unset so bench
# commands stay isolated in /home/frappe/bench-data/frappe-bench/env.
# Also append to ~/.profile and ~/.bashrc because login shells (`bash -lc`) in
# frappe/bench reset PATH for pyenv/nvm.
ENV PATH="/workspace/frappe-vscode/.venv/bin:/home/frappe/.local/bin:${PATH}"
RUN printf '\n# Prepend isolated extension dev/test virtualenv (leaving VIRTUAL_ENV unset for bench)\nexport PATH="/workspace/frappe-vscode/.venv/bin:$PATH"\n' >> /home/frappe/.profile \
    && printf '\n# Prepend isolated extension dev/test virtualenv (leaving VIRTUAL_ENV unset for bench)\nexport PATH="/workspace/frappe-vscode/.venv/bin:$PATH"\n' >> /home/frappe/.bashrc
