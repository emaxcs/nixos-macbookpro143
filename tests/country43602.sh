#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Test the two real country translation functions on a little-endian host.
set -euo pipefail
src=$(realpath "$1")
tmp=$(mktemp -d)
trap 'rm -f "$tmp/check.c" "$tmp/check"; rmdir "$tmp"' EXIT
{
  cat <<'C'
#include <stdbool.h>
#include <stdint.h>
#include <errno.h>
#include <string.h>
#include <assert.h>
typedef int32_t s32;
typedef uint32_t __le32;
#define BRCMF_COUNTRY_BUF_SZ 4
#define cpu_to_le32(v) (v)
#define brcmf_dbg(...) ((void)0)
struct brcmfmac_pd_cc_entry { char iso3166[4], cc[4]; s32 rev; };
struct brcmfmac_pd_cc { int table_size; struct brcmfmac_pd_cc_entry table[1]; };
struct settings { bool trivial_ccode_map; struct brcmfmac_pd_cc *country_codes; };
struct bus { unsigned chip; };
struct brcmf_pub { struct bus *bus_if; struct settings *settings; };
C
  grep -E '^#define BRCM_CC_.*_CHIP_ID' "$src/include/brcm_hw_ids.h"
  sed -n '/^struct brcmf_fil_country_le {/,/^};/p' "$src/brcmfmac/fwil_types.h"
  sed -n '/^static bool brmcf_use_iso3166_ccode_fallback(/,/^}/p; /^static s32 brcmf_translate_country_code(/,/^}/p' "$src/brcmfmac/cfg80211.c"
  cat <<'C'
int main(void)
{
    struct settings settings = {0};
    struct bus bus = { .chip = BRCM_CC_43602_CHIP_ID };
    struct brcmf_pub drvr = { &bus, &settings };
    struct brcmf_fil_country_le req = { "00", 245, "00" };
    assert(!brcmf_translate_country_code(&drvr, "FR", &req));
    assert(!strcmp(req.country_abbrev, "FR") && !strcmp(req.ccode, "FR"));
    assert(req.rev == 0);
    req.rev = 245;
    assert(brcmf_translate_country_code(&drvr, "FR", &req) == -EAGAIN);
    assert(req.rev == 245);
    /* Synthetic mapping in memory, never submitted to hardware. */
    struct brcmfmac_pd_cc map = {1, {{"FR", "FR", 1234}}};
    settings.country_codes = &map;
    memcpy(req.country_abbrev, "00", 3);
    assert(!brcmf_translate_country_code(&drvr, "FR", &req));
    assert(req.rev == 1234);
    return 0;
}
C
} > "$tmp/check.c"
cc -Wall -Wextra -Werror "$tmp/check.c" -o "$tmp/check"
"$tmp/check"
echo "BCM43602 Linux translation: fallback, unchanged country and platform map passed"
