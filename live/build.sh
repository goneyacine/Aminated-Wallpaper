#!/bin/sh
# Builds the program into BUILD (default ../build) as NAME.exe and the same program as a screensaver. build.sh [NAME] [BUILD]
# The ready-made download is built with MARCH=x86-64-v2, so that it also runs on processors without AVX2.
cd "$(dirname "$0")" || exit 1
HERE=$(pwd); NAME=${1:-RainyDesk}; OUT=${2:-../build}
T=../tools/llvm-mingw-20261215-ucrt-x86_64/bin
FLAGS="-std=c++20 -O2 -march=${MARCH:-x86-64-v3} -municode -DUNICODE -D_UNICODE -DWINVER=0x0A00 -D_WIN32_WINNT=0x0A00 -DNTDDI_VERSION=0x0A000006 -Wall -Wextra -Wno-missing-field-initializers -Wno-missing-designated-field-initializers"
$T/llvm-windres.exe app.rc -O coff -o "$OUT/app.res" || exit 1
$T/clang++.exe $FLAGS -c -o "$OUT/main.o" main.cpp & A=$!
$T/clang++.exe $FLAGS -c -o "$OUT/gpu.o" gpu.cpp & B=$!
wait $A || { wait $B; exit 1; }
wait $B || exit 1
$T/clang++.exe -static -municode -mwindows -o "$OUT/$NAME.exe" "$OUT/main.o" "$OUT/gpu.o" "$OUT/app.res" -ld3d11 -ldxgi -ld3dcompiler -lole32 -loleaut32 -loleacc -lwindowscodecs -luuid -lgdi32 -luser32 -lshell32 -lshlwapi -ldwmapi -ladvapi32 -lxaudio2_9 -ld2d1 -ldwrite -lmfuuid || exit 1
cp "$OUT/$NAME.exe" "$OUT/$NAME.scr"
