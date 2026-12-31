#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Exercise Linux's actual D11 implementation without a running kernel.
set -euo pipefail
src=$(realpath "$1")
tmp=$(mktemp -d)
trap 'rm -f "$tmp/check.c" "$tmp/check"; rmdir "$tmp"' EXIT
{
  cat <<'C'
#include <stdint.h>
#include <assert.h>
typedef uint8_t u8;
typedef uint16_t u16;
#define WARN_ON(x) assert(!(x))
#define WARN_ONCE(x, ...) assert(!(x))
#define EXPORT_SYMBOL(x)
#include <brcmu_d11.h>
C
  grep -E '^#define[[:space:]]+CH_(.*APART|MAX_2G_CHANNEL)' "$src/include/brcmu_wifi.h"
  sed -n '/^static inline .* brcmu_maskset16(/,/^}/p; /^static inline .* brcmu_maskget16(/,/^}/p' "$src/include/brcmu_utils.h"
  sed '/^#include/d' "$src/brcmutil/d11.c"
  cat <<'C'
int main(void)
{
    struct brcmu_d11inf d11 = { .io_type = BRCMU_D11AC_IOTYPE };
    static const u16 v[] = {0xd064,0xd068,0xd06c,0xd070,
                            0xd866,0xd966,0xd86e,0xd96e,
                            0xe06a,0xe16a,0xe26a,0xe36a};
    brcmu_d11_attach(&d11);
    for (unsigned i = 0; i < sizeof(v) / sizeof(*v); i++) {
        struct brcmu_chan ch = { .chspec = v[i] };
        d11.decchspec(&ch);
        assert(ch.band == BRCMU_CHAN_BAND_5G);
        assert(ch.control_ch_num == 100 + 4 * (i % 4));
        assert(ch.chnum == (v[i] & 255));
        assert(ch.bw == (i < 4 ? BRCMU_CHAN_BW_20 :
                         i < 8 ? BRCMU_CHAN_BW_40 : BRCMU_CHAN_BW_80));
        ch.chspec = 0;
        d11.encchspec(&ch);
        assert(ch.chspec == v[i]);
    }
    return 0;
}
C
} > "$tmp/check.c"
cc -Wall -Wextra -Werror -I"$src/include" "$tmp/check.c" -o "$tmp/check"
"$tmp/check"
echo "D11AC: 12 Linux encode/decode vectors passed"
