#!/usr/bin/env bash
# Install the user-space tools of the question-bank builder, without root:
#   c       a C compiler wrapper  $QGEN_TOOLS/bin/cc11   (system GNU gcc if present, else Debian gcc-14 unpacked)
#   cpp     a C++ compiler wrapper $QGEN_TOOLS/bin/cxx17 (system GNU g++ if present, else Debian g++-14 on top of c)
#   images  the SVG renderer      $QGEN_TOOLS/bin/resvg  (system resvg or the Debian package)
#           and fonts             $QGEN_TOOLS/fonts      (Liberation Sans = Arial metrics, DejaVu; system or Debian)
# Usage: bash setup_tools.sh [c] [cpp] [images]     (no argument: c and images). Python questions need nothing extra.
# Idempotent: run it at the start of a session. Default location: ~/.cache/qgen
# Answer keys come from gcc's messages, so a real GNU gcc is needed: Apple's "gcc" is clang and is skipped
# (on macOS: brew install gcc). The download fallback needs apt-get and dpkg-deb; it is written for Debian 13
# (trixie) on x86_64, and other releases may need other package names.
set -euo pipefail

DEST="${QGEN_TOOLS:-$HOME/.cache/qgen}"
WANT=" ${*:-c images} "
if [[ "$WANT" == *" cpp "* && "$WANT" != *" c "* ]]; then WANT="$WANT c "; fi   # g++ goes on top of the C toolchain
want() { [[ "$WANT" == *" $1 "* ]]; }
for arg in "$@"; do
    case "$arg" in c|cpp|images) ;; *) echo "unknown component '$arg' (use: c, cpp, images)" >&2; exit 2 ;; esac
done
APTDIR="$DEST/apt"
GCC_TC="$DEST/gcc"
mkdir -p "$DEST/bin"
APTOPT=(-o "Dir::State::Lists=$APTDIR/lists" -o "Dir::Cache=$APTDIR/cache"
        -o Debug::NoLocking=1 -o "APT::Sandbox::User=$(id -un)")

no_fallback() {  # no_fallback <what is missing> <why the Debian fallback cannot run>
    cat >&2 <<EOF
error: $1 is not installed, and the download fallback cannot run here ($2).
Install the tools with the system's package manager, then run this script again. For example:
  Debian/Ubuntu: sudo apt install gcc g++ resvg fonts-liberation fonts-dejavu-core
  Fedora:        sudo dnf install gcc gcc-c++ liberation-sans-fonts dejavu-sans-fonts   (resvg: cargo install resvg)
  macOS:         brew install gcc resvg && brew install --cask font-liberation font-dejavu
Or point qb at a compiler directly: QGEN_CC=<GNU C compiler>, QGEN_CXX=<GNU C++ compiler>.
EOF
    exit 1
}

need_debian() {  # need_debian <what> [any-arch]: the fallback needs apt-get and dpkg-deb (and x86_64 for compilers)
    if ! command -v apt-get >/dev/null 2>&1 || ! command -v dpkg-deb >/dev/null 2>&1; then
        no_fallback "$1" "it needs apt-get and dpkg-deb"
    fi
    if [ "${2:-}" != any-arch ] && [ "$(uname -m)" != x86_64 ]; then
        no_fallback "$1" "the compiler download is written for x86_64, and this machine is $(uname -m)"
    fi
}

apt_update() {
    mkdir -p "$DEST/debs" "$APTDIR/lists/partial" "$APTDIR/cache/archives/partial"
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

find_gnu() {  # find_gnu gcc|g++: print the path of a GNU compiler on PATH (not Apple's clang named gcc)
    local cand
    for cand in "$1" "$1-16" "$1-15" "$1-14" "$1-13" "$1-12"; do
        if command -v "$cand" >/dev/null 2>&1 && ! "$cand" --version 2>/dev/null | grep -qi clang; then
            command -v "$cand"
            return 0
        fi
    done
    return 1
}

unpack_c_toolchain() {  # Debian gcc-14 with binutils and libc headers in $GCC_TC (also the base for g++)
    need_debian "a C compiler (GNU gcc)"
    echo "unpacking Debian gcc-14 into $GCC_TC ..."
    local toolchain=(gcc-14 gcc-14-x86-64-linux-gnu cpp-14 cpp-14-x86-64-linux-gnu libgcc-14-dev
                     binutils binutils-x86-64-linux-gnu libc6-dev libc6 linux-libc-dev)
    local runtime=(libisl23 libmpc3 libmpfr6 libbinutils libctf0 libctf-nobfd0 libsframe1)
    download "${toolchain[@]}" "${runtime[@]}"
    rm -rf "$GCC_TC"
    unpack "$GCC_TC/root" "${toolchain[@]}"
    unpack "$GCC_TC/rt" "${runtime[@]}"    # libraries for the compiler itself (never libc)
    (cd "$GCC_TC/root" && { [ -e lib ] || ln -s usr/lib lib; } && { [ -e lib64 ] || ln -s usr/lib64 lib64; })
    ln -sf /usr/lib/x86_64-linux-gnu/libgcc_s.so.1 "$GCC_TC/root/usr/lib/x86_64-linux-gnu/libgcc_s.so.1"
}

# ---------------------------------------------------------------- C compiler
if want c && [ ! -x "$DEST/bin/cc11" ]; then
    if SYS_CC=$(find_gnu gcc); then
        echo "using the system gcc: $SYS_CC"
        printf '#!/bin/sh\nexec "%s" "$@"\n' "$SYS_CC" > "$DEST/bin/cc11"
    else
        echo "no system GNU gcc"
        unpack_c_toolchain
        cat > "$DEST/bin/cc11" <<EOF
#!/bin/sh
TC="$GCC_TC"
PATH="\$TC/root/usr/bin:\$PATH" LD_LIBRARY_PATH="\$TC/rt/usr/lib/x86_64-linux-gnu" exec "\$TC/root/usr/bin/x86_64-linux-gnu-gcc-14" --sysroot="\$TC/root" "\$@"
EOF
    fi
    chmod +x "$DEST/bin/cc11"
fi

# ---------------------------------------------------------------- C++ compiler
if want cpp && [ ! -x "$DEST/bin/cxx17" ]; then
    if SYS_CXX=$(find_gnu g++); then
        echo "using the system g++: $SYS_CXX"
        printf '#!/bin/sh\nexec "%s" "$@"\n' "$SYS_CXX" > "$DEST/bin/cxx17"
    else
        need_debian "a C++ compiler (GNU g++)"
        echo "no system GNU g++"
        [ -d "$GCC_TC/rt" ] || unpack_c_toolchain    # g++ needs the C toolchain (binutils, libc headers)
        echo "unpacking Debian g++-14 into $GCC_TC ..."
        download g++-14 g++-14-x86-64-linux-gnu libstdc++-14-dev
        unpack "$GCC_TC/root" g++-14 g++-14-x86-64-linux-gnu libstdc++-14-dev
        cat > "$DEST/bin/cxx17" <<EOF
#!/bin/sh
TC="$GCC_TC"
PATH="\$TC/root/usr/bin:\$PATH" LD_LIBRARY_PATH="\$TC/rt/usr/lib/x86_64-linux-gnu" exec "\$TC/root/usr/bin/x86_64-linux-gnu-g++-14" --sysroot="\$TC/root" "\$@"
EOF
    fi
    chmod +x "$DEST/bin/cxx17"
fi

# ---------------------------------------------------------------- resvg + fonts
if want images && [ ! -x "$DEST/bin/resvg" ]; then
    if command -v resvg >/dev/null 2>&1; then
        echo "using the system resvg"
        ln -sf "$(command -v resvg)" "$DEST/bin/resvg"
    else
        need_debian "the SVG renderer resvg" any-arch
        echo "unpacking Debian resvg ..."
        download resvg
        rm -rf "$DEST/resvg"
        unpack "$DEST/resvg" resvg
        ln -sf "$DEST/resvg/usr/bin/resvg" "$DEST/bin/resvg"
    fi
fi

REQUIRED_FONTS=(LiberationSans-Regular.ttf LiberationSans-Bold.ttf DejaVuSans.ttf)   # see qbank/tools.py FONTS
fonts_complete() { local f; for f in "${REQUIRED_FONTS[@]}"; do [ -e "$DEST/fonts/$f" ] || return 1; done; }
copy_fonts() {  # copy_fonts <dir>: the Liberation Sans/Mono and DejaVu Sans files found under dir
    find "$1" \( -name 'LiberationSans-*.ttf' -o -name 'LiberationMono-*.ttf' -o -name 'DejaVuSans*.ttf' \) \
        -exec cp {} "$DEST/fonts/" \; 2>/dev/null || true
}
if want images && ! fonts_complete; then
    mkdir -p "$DEST/fonts"
    for dir in /usr/share/fonts /usr/local/share/fonts "$HOME/.local/share/fonts" "$HOME/.fonts" \
               "$HOME/Library/Fonts" /Library/Fonts /opt/homebrew/share/fonts; do
        if [ -d "$dir" ]; then copy_fonts "$dir"; fi
    done
    if fonts_complete; then
        echo "using the system fonts"
    else
        need_debian "the fonts Liberation Sans and DejaVu Sans" any-arch
        echo "unpacking fonts ..."
        download fonts-liberation fonts-dejavu-core
        rm -rf "$DEST/fontpkgs"
        unpack "$DEST/fontpkgs" fonts-liberation fonts-dejavu-core
        copy_fonts "$DEST/fontpkgs"
        fonts_complete || { echo "error: the font packages did not contain ${REQUIRED_FONTS[*]}" >&2; exit 1; }
    fi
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
