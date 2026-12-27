#!/bin/bash
# The recorded environment of Edition 14 on a disposable GitHub runner.
set -euxo pipefail
sudo sysctl -w kernel.apparmor_restrict_unprivileged_userns=0
sudo apt-get update -qq
sudo apt-get install -y -qq xserver-xorg-core xserver-xorg-video-dummy xfwm4 at-spi2-core python3-gi gir1.2-gtk-3.0 dbus-x11 xauth x11-utils geany geany-common libjson-glib-dev pkg-config libgtk-3-dev gcc pandoc >/dev/null
curl -fsSLo /tmp/c.zip https://storage.googleapis.com/chrome-for-testing-public/159.0.8154.112/linux64/chrome-linux64.zip
sudo unzip -q /tmp/c.zip -d /opt/c
curl -fsSLo /tmp/n.tgz https://github.com/neovim/neovim/releases/download/v0.10.4/nvim-linux-x86_64.tar.gz
sudo tar xzf /tmp/n.tgz -C /opt
/usr/bin/python3 -m venv --system-site-packages /tmp/v
/tmp/v/bin/pip install -q playwright==1.63.0 jsonschema==4.26.0 pyyaml
{ echo "CU_CHROMIUM=/opt/c/chrome-linux64/chrome"; echo "CU_NVIM=/opt/nvim-linux-x86_64/bin/nvim"; echo "CU_GI_PYTHON=/usr/bin/python3"; } >> "$GITHUB_ENV"
echo /tmp/v/bin >> "$GITHUB_PATH"
