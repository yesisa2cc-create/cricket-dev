#!/usr/bin/env bash
# Builds the mock test page, then runs every test_*.py. Each test prints what it
# checked and ends with a list of page errors, which should be [].
set -e
cd "$(dirname "$0")"
python3 build_test_page.py
for t in test_*.py; do
  echo "=================== $t"
  python3 "$t"
done
