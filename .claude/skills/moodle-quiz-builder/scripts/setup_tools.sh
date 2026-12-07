#!/usr/bin/env bash
# Install the user-space tools of the question-bank builder, without root:
#   c       a C compiler wrapper  $QGEN_TOOLS/bin/cc11   (system gcc if present, else Debian gcc-14 unpacked)
#   cpp     a C++ compiler wrapper $QGEN_TOOLS/bin/cxx17 (system g++ if present, else Debian g++-14 on top of c)
#   images  the SVG renderer      $QGEN_TOOLS/bin/resvg  (system resvg or the Debian package)
#           and fonts             $QGEN_TOOLS/fonts      (Liberation Sans = Arial metrics, DejaVu)
# Usage: bash setup_tools.sh [c] [cpp] [images]     (no argument: c and images). Python questions need nothing extra.
# Idempotent: run it at the start of a session. Default location: ~/.cache/qgen
# The download fallback is written for Debian 13 (trixie); other releases may need other package names.
set -euo pipefail

DEST="${QGEN_TOOLS:-$HOME/.cache/qgen}"
WANT=" ${*:-c images} "
if [[ "$WANT" == *" cpp "* && "$WANT" != *" c "* ]]; then WANT="$WANT c "; fi   # g++ goes on top of the C toolchain
want() { [[ "$WANT" == *" $1 "* ]]; }
for arg in "$@"; do
    case "$arg" in c|cpp|images) ;; *) echo "unknown component '$arg' (use: c, cpp, images)" >&2; exit 2 ;; esac
done
APTDIR="$DEST/apt"
mkdir -p "$DEST/bin" "$DEST/debs" "$APTDIR/lists/partial" "$APTDIR/cache/archives/partial"
APTOPT=(-o "Dir::State::Lists=$APTDIR/lists" -o "Dir::Cache=$APTDIR/cache"
        -o Debug::NoLocking=1 -o "APT::Sandbox::User=$(id -un)")

apt_update() {
    if [ ! -e "$APTDIR/lists/.updated" ]; then
        echo "refreshing package lists (private copy in $APTDIR)..."
        apt-get "${APTOPT[@]}" update >/dev/null
        touch "$APTDIR/lists/.updated"
    fi
}

download() {  # apt-get download verifies the packages against the signed Debian indices
    apt_update
    (cd "$DEST/debs" && apt-get "${APTOPT[@]}" download "$@" >/dev/null)
}

unpack() {  # unpack <target dir> <package name>...
    local target="$1"; shift
    mkdir -p "$target"
    for pkg in "$@"; do
        local deb
        deb=$(ls "$DEST/debs/${pkg}_"*.deb | head -n 1)
        dpkg-deb -x "$deb" "$target"
    done
}

# ---------------------------------------------------------------- C compiler
if want c && [ ! -x "$DEST/bin/cc11" ]; then
    if command -v gcc >/dev/null 2>&1; then
        echo "using the system gcc"
        printf '#!/bin/sh\nexec gcc "$@"\n' > "$DEST/bin/cc11"
    else
        echo "no system gcc: unpacking Debian gcc-14 into $DEST/gcc ..."
        TOOLCHAIN=(gcc-14 gcc-14-x86-64-linux-gnu cpp-14 cpp-14-x86-64-linux-gnu libgcc-14-dev
                   binutils binutils-x86-64-linux-gnu libc6-dev libc6 linux-libc-dev)
        RUNTIME=(libisl23 libmpc3 libmpfr6 libbinutils libctf0 libctf-nobfd0 libsframe1)
        download "${TOOLCHAIN[@]}" "${RUNTIME[@]}"
        rm -rf "$DEST/gcc"
        unpack "$DEST/gcc/root" "${TOOLCHAIN[@]}"
        unpack "$DEST/gcc/rt" "${RUNTIME[@]}"    # libraries for the compiler itself (never libc)
        (cd "$DEST/gcc/root" && { [ -e lib ] || ln -s usr/lib lib; } && { [ -e lib64 ] || ln -s usr/lib64 lib64; })
        ln -sf /usr/lib/x86_64-linux-gnu/libgcc_s.so.1 "$DEST/gcc/root/usr/lib/x86_64-linux-gnu/libgcc_s.so.1"
        cat > "$DEST/bin/cc11" <<EOF
#!/bin/sh
TC="$DEST/gcc"
PATH="\$TC/root/usr/bin:\$PATH" LD_LIBRARY_PATH="\$TC/rt/usr/lib/x86_64-linux-gnu" exec "\$TC/root/usr/bin/x86_64-linux-gnu-gcc-14" --sysroot="\$TC/root" "\$@"
EOF
    fi
    chmod +x "$DEST/bin/cc11"
fi

# ---------------------------------------------------------------- C++ compiler
if want cpp && [ ! -x "$DEST/bin/cxx17" ]; then
    if command -v g++ >/dev/null 2>&1; then
        echo "using the system g++"
        printf '#!/bin/sh\nexec g++ "$@"\n' > "$DEST/bin/cxx17"
    else
        echo "no system g++: unpacking Debian g++-14 into $DEST/gcc ..."
        download g++-14 g++-14-x86-64-linux-gnu libstdc++-14-dev
        unpack "$DEST/gcc/root" g++-14 g++-14-x86-64-linux-gnu libstdc++-14-dev
        cat > "$DEST/bin/cxx17" <<EOF
#!/bin/sh
TC="$DEST/gcc"
PATH="\$TC/root/usr/bin:\$PATH" LD_LIBRARY_PATH="\$TC/rt/usr/lib/x86_64-linux-gnu" exec "\$TC/root/usr/bin/x86_64-linux-gnu-g++-14" --sysroot="\$TC/root" "\$@"
EOF
    fi
    chmod +x "$DEST/bin/cxx17"
fi

# ---------------------------------------------------------------- resvg + fonts
if want images && [ ! -x "$DEST/bin/resvg" ]; then
    if command -v resvg >/dev/null 2>&1; then
        ln -sf "$(command -v resvg)" "$DEST/bin/resvg"
    else
        echo "unpacking Debian resvg ..."
        download resvg
        rm -rf "$DEST/resvg"
        unpack "$DEST/resvg" resvg
        ln -sf "$DEST/resvg/usr/bin/resvg" "$DEST/bin/resvg"
    fi
fi
if want images && [ ! -d "$DEST/fonts" ]; then
    echo "unpacking fonts ..."
    download fonts-liberation fonts-dejavu-core
    rm -rf "$DEST/fontpkgs"
    unpack "$DEST/fontpkgs" fonts-liberation fonts-dejavu-core
    mkdir -p "$DEST/fonts"
    find "$DEST/fontpkgs" \( -name 'LiberationSans-*.ttf' -o -name 'LiberationMono-*.ttf' -o -name 'DejaVuSans*.ttf' \) \
        -exec cp {} "$DEST/fonts/" \;
fi

# ---------------------------------------------------------------- smoke tests
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT
msg="tools ready in $DEST:"
if want c; then
    printf '#include <stdio.h>\nint main(void)\n{\n    printf("ok\\n");\n    return 0;\n}\n' > "$TMP/t.c"
    "$DEST/bin/cc11" -std=c11 -pedantic -Wall -Wextra -o "$TMP/t" "$TMP/t.c" && [ "$("$TMP/t")" = ok ]
    msg="$msg $("$DEST/bin/cc11" --version | head -n 1);"
fi
if want cpp; then
    printf '#include <iostream>\nint main()\n{\n    std::cout << "ok\\n";\n}\n' > "$TMP/t.cpp"
    "$DEST/bin/cxx17" -std=c++17 -pedantic -Wall -Wextra -o "$TMP/tpp" "$TMP/t.cpp" && [ "$("$TMP/tpp")" = ok ]
    msg="$msg $("$DEST/bin/cxx17" --version | head -n 1);"
fi
if want images; then
    printf '<svg xmlns="http://www.w3.org/2000/svg" width="40" height="20"><text x="2" y="15" font-family="Liberation Sans">ok</text></svg>' > "$TMP/t.svg"
    "$DEST/bin/resvg" --skip-system-fonts --use-fonts-dir "$DEST/fonts" "$TMP/t.svg" "$TMP/t.png"
    msg="$msg resvg $("$DEST/bin/resvg" --version) + fonts;"
fi
echo "$msg"
