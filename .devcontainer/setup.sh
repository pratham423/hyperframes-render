#!/usr/bin/env bash
# One-time provisioning for a HyperFrames render box in GitHub Codespaces.
# Runs automatically via "postCreateCommand" the first time a codespace starts.
set -euo pipefail

echo "::group::Node version check (hyperframes needs >=22.19.0)"
node --version
node -e 'const [a,b]=process.versions.node.split(".").map(Number);if(a<22||(a===22&&b<19)){console.error("Node "+process.versions.node+" is too old; need >=22.19.0");process.exit(1)}'
echo "::endgroup::"

echo "::group::System packages (FFmpeg + headless-Chrome libraries)"
sudo apt-get update -qq
sudo apt-get install -y -qq \
  ffmpeg \
  libnss3 libnspr4 libatk1.0-0 libatk-bridge2.0-0 libcups2 libdrm2 \
  libxkbcommon0 libxcomposite1 libxdamage1 libxfixes3 libxrandr2 libgbm1 \
  libasound2 libpango-1.0-0 libcairo2 libatspi2.0-0 libx11-xcb1 \
  libxcb-dri3-0 libxshmfence1 fonts-liberation
echo "::endgroup::"

echo "::group::HyperFrames CLI"
npm install -g hyperframes@latest
hyperframes --version
echo "::endgroup::"

echo "::group::Headless Chrome for HyperFrames"
hyperframes browser ensure
hyperframes doctor || true
echo "::endgroup::"

echo
echo "Ready. Render the sample with:  ./render.sh project"
