#!/usr/bin/env bash
set -euo pipefail

patches="$GITHUB_WORKSPACE/downstream/patches/linux"
apply_once() {
  if git apply --reverse --check "$1" 2>/dev/null; then
    echo "Already present: $(basename "$1")"
  else
    git apply "$1"
  fi
}
apply_once "$patches/arm64e-env.patch"
apply_once "$patches/arm64e-libcc.patch"
apply_once "$patches/sheng-libcc-division.patch"
patch=arm64-lse-atomics-feature-guard.patch
series=profiles/arch/arm64e/patches/xnu/series
# The planner resolves each path relative to the series file.
if ! grep -Fxq "../../../../../patches/xnu-12377/$patch" "$series"; then
  apply_once "$patches/arm64e-series.patch"
fi
if test -e "patches/xnu-12377/$patch"; then
  cmp "$patches/$patch" "patches/xnu-12377/$patch"
else
  cp "$patches/$patch" "patches/xnu-12377/$patch"
fi
# UniXNU PR #350, TongHuaQWQ (b920e3a). Linux Clang returns the same
# member thunk for different drivers, so IOMFB misses power callbacks
# and the panel keeps showing the loader even when SSH is online.
patch=linux-iokit-vtable-compare.patch
if ! grep -Fq "/$patch" "$series"; then
  cp "$patches/$patch" "patches/xnu-12377/$patch"
  echo "../../../../../patches/xnu-12377/$patch" >> "$series"
fi

patch=scripts/linux/iig-port-darwin-target.patch
grep -q '^+++ b/iig.cpp' "$patch"
if ! grep -Fq 'OSMemberFunctionCast(cfnty, &(self), func)' "$patch"; then
  printf '\n' >> "$patch"
  cat "$patches/iig-kernel-cast.patch" >> "$patch"
fi
