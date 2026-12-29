# Frappe Bench Dev Container & CI E2E Runtime (Debian 13 / trixie)
# Extends docker.io/frappe/bench:latest with headless VS Code / Electron runtime
# libraries so Extension Host E2E tests (`xvfb-run -a npm run test:e2e`) run
# identically inside local Dev Containers and GitHub Actions CI.
FROM docker.io/frappe/bench:latest

USER root

RUN apt-get update && apt-get install -y --no-install-recommends \
    xvfb \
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
