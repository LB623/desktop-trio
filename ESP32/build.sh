#!/usr/bin/env bash
# Build only. Device access is confined to the separate flash tool.
set -eu
# Keep the core and PlatformIO's physical project path under the same prefix.
cd -P "$(dirname "$0")"
export PLATFORMIO_CORE_DIR="$PWD/.pio-core"
export PLATFORMIO_SETTING_ENABLE_TELEMETRY=no PLATFORMIO_DISABLE_UPGRADE_CHECK=true
export PIP_DISABLE_PIP_VERSION_CHECK=1 PYTHONDONTWRITEBYTECODE=1

if [[ $# -gt 1 || ( $# -eq 1 && "$1" != --offline ) ]]; then
    echo 'Usage: ./build.sh [--offline]' >&2
    exit 2
fi
python=.venv/bin/python
if [[ $# -eq 1 ]]; then
    for file in "$python" .pio-core/platforms/espressif32/.piopm \
        .pio-core/packages/{tool-scons,tool-esptoolpy,toolchain-xtensa-esp32,framework-arduinoespressif32}/.piopm
    do
        [[ -f "$file" ]] || { echo "离线缓存中缺少 $file，请先联网运行 ./build.sh" >&2; exit 1; }
    done
else
    [[ -x "$python" ]] || python3.11 -m venv .venv
    if ! "$python" -c 'import platformio' 2>/dev/null; then
        "$python" -m pip install 'platformio==6.2.0'
    fi
fi
# Set PlatformIO's normal project checksum on the first build. Otherwise
# the metadata query below treats the just-built images as stale.
"$python" -m platformio run -e keyes
exec "$python" tools/firmware.py
