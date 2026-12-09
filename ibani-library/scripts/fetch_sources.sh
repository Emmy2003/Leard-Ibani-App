#!/usr/bin/env bash
# Re-download the source files and record the commit each came from.
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p sources
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT

clone() { git clone --depth 1 --quiet "https://github.com/$1.git" "$tmp/$2"; echo "$1 $(git -C "$tmp/$2" rev-parse HEAD)" >> "$tmp/COMMITS.txt"; }
clone Tamuno-omi/Ibani-dictionary dict
clone williampepple1/ibani_music music
clone williampepple1/ibani-tts tts
clone KuthumiPepple/Ibani android

cp "$tmp/dict/dictionary.db" "$tmp/dict/IbaniDictionary.json" sources/
cp "$tmp/music/src/data/ibaniSongs.js" sources/
cp "$tmp/COMMITS.txt" sources/COMMITS.txt

python3 -m ibani.build --dictionary-db sources/dictionary.db \
  --dictionary-json sources/IbaniDictionary.json --songs-js sources/ibaniSongs.js \
  --commits-file sources/COMMITS.txt --out .
