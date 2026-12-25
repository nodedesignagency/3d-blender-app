#!/usr/bin/env bash
# Shows the welcome screen without Xcode: the app's own press and film, with the words and the button drawn in a browser.
#   tools/preview/run.sh            # build/billet.mp4
#   tools/preview/run.sh 2 7.4 12   # those moments, as pictures in build/shots
set -euo pipefail
cd "$(dirname "$0")/../.."
rm -rf build/preview && mkdir -p build/preview
"${SWIFTC:-swiftc}" -o build/play Billet/Engine/*.swift tools/preview/main.swift
build/play Billet/Resources/press.reel build/preview
node tools/preview/render.js "$@"
