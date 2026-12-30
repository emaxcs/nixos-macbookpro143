#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Run only in the extracted brcmfmac source directory.
set -euo pipefail
diff=$1/linux-dab5da625c6c.patch
if grep -Eq 'brcmf_pcie_43602_apple_femctrl|DISCRETE_FEMCTRL_MODE|mbp143_restore_fem' pcie.c; then
  # Never stack this backport with a partial or diverging implementation.
  patch --dry-run --force --reverse --fuzz=0 pcie.c < "$diff" >/dev/null || {
    echo 'Unrecognized BCM43602 FEM implementation, review pcie.c' >&2
    exit 1
  }
  echo 'BCM43602 FEM: native upstream implementation'
else
  patch --batch --forward --fuzz=0 pcie.c < "$diff"
  echo 'BCM43602 FEM: backported Linux dab5da625c6c'
fi
test "$(grep -Fc 'brcmf_pcie_43602_apple_femctrl(devinfo);' pcie.c)" = 1
