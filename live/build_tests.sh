#!/bin/sh
# Builds the tests into ../build-next/tests.exe
cd "$(dirname "$0")" || exit 1
mkdir -p ../build-next
../tools/llvm-mingw-20261215-ucrt-x86_64/bin/clang++ -std=c++20 -O2 -static -DUNICODE -D_UNICODE -DWINVER=0x0A00 -D_WIN32_WINNT=0x0A00 -DNTDDI_VERSION=0x0A000006 tests.cpp -o ../build-next/tests.exe -lole32 -loleaut32 -luuid -lgdi32 -luser32 -ladvapi32 -ldwmapi -ld2d1 -ldwrite -lwindowscodecs -lmfuuid -lshell32 -lshlwapi -loleacc
