#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# The relay uses Type=notify. Never request a scan until it is active.
set -eu
for _ in {1..40}; do
  if systemctl is-active --quiet t1bridge-keybag.service; then
    exit 0
  fi
  sleep 0.25
done
echo 'T1 keybag relay not ready after 10 seconds' >&2
exit 1
