#!/usr/bin/env bash
# Checks what can be checked without Xcode: the press itself, the reel, and that every file parses.
set -euo pipefail
cd "$(dirname "$0")/../.."
SWIFTC="${SWIFTC:-swiftc}"
mkdir -p build
"$SWIFTC" -frontend -parse Billet/*/*.swift
python3 scripts/check-names.py
"$SWIFTC" -o build/check Billet/Engine/*.swift tools/check/main.swift
build/check Billet/Resources/press.reel
