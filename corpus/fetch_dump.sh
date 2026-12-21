#!/bin/bash
# Download all parts of a pages-articles-multistream dump and verify their SHA-1.
#   corpus/fetch_dump.sh dewiki 20261201 data
set -euo pipefail
wiki=$1 date=$2 dir=$3
base=https://dumps.wikimedia.org/$wiki/$date
mkdir -p "$dir"
curl -fsS "$base/$wiki-$date-sha1sums.txt" |
  grep -E "pages-articles-multistream[0-9]+\.xml-p[0-9]+p[0-9]+\.bz2$" > "$dir/$wiki-$date.sha1"
cd "$dir"
# Wikimedia asks for few parallel connections: two at a time.
awk -v b="$base" '{print b "/" $2}' "$wiki-$date.sha1" |
  xargs -P 2 -n 1 curl -fsS --retry 5 -C - -O
sha1sum -c "$wiki-$date.sha1"
