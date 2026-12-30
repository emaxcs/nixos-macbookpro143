#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
set -euo pipefail
cd "$1/crates/t1-import"
grep -q '"online-recovery"' Cargo.toml
sed -i 's/, "online-recovery"//;s/, "usb-cycle-guard"//' Cargo.toml
sed -i '/^pub mod recovery;$/d;/^pub mod usb_cycle;$/d' src/lib.rs
cp "$2" src/bin/t1-import-backup.rs
