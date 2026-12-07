# Toolchains

Type Shelf needs a cross toolchain per target. The pTOS repository has the
full, tested instructions, including installing without sudo:
<https://github.com/kelihlodversson/pTOS/blob/master/.claude/skills/toolchain-install/SKILL.md>

## m68k (the real target)

The `m68k-atari-mintelf-` toolchain. It links a hybrid executable: a GEMDOS PRG
that is also an ELF, so the same `TYPESHLF.PRG` loads on real TOS, EmuTOS and
pTOS.

Ubuntu (this is what CI does):

    sudo add-apt-repository -y ppa:vriviere/mintelf
    sudo apt-get update
    sudo apt-get install -y cross-mintelf-essential

macOS: Thorsten Otto's archives from <https://tho-otto.m68k.eu/crossmint.php>
(`binutils-*-mintelf-*-bin-macos`, `gcc-*-mintelf-*-bin-macos` and
`mintlib-*-mintelf-*-dev`), extracted into `/opt/cross-mint`, then:

    export PATH=/opt/cross-mint/bin:$PATH

libcmini's configuration also needs Python 3 and kconfiglib:

    pip3 install kconfiglib

## ARM (runs on pTOS ARM)

    sudo apt-get install -y gcc-arm-none-eabi       # Ubuntu
    brew install gcc-arm-embedded                   # macOS

`make arm` builds libcmini and gemlib for ARM from the submodules and links
`build/arm/TYPESHLF.PRG`. It needs kconfiglib, as the m68k build does.

## x32 (pTOS)

Install the pTOS x32 SDK from the pTOS source tree, then initialize the
submodules and build the shared runtime.

    bash tools/install-ptos-toolchain.sh x86_64
    git submodule update --init --recursive
    make pc-x86_64-desktop_defconfig
    make -j4

In TypeShelf, run `make x32 PTOS=../pTOS` to build `TYPESHLF.PRG` and
`TYPESHLF.RSC` under `build/x32/`. The build defaults to
`x86_64-unknown-ptos-elfx32-gcc`. Use `X32_CROSS_COMPILE` to select an SDK at a
specific path. CI pins the pTOS #1110 userspace VDI runtime.

TypeShelf uses the pTOS GEMlib archive for caller-owned AES bindings and
ordinary GEMlib VDI parameter blocks with `libvdi.so`. It uses the startup
object and shared `libc.so` from `obj/pt-libc-build`.

Install pTOS's staged `obj/ldso/runtime/GEMSYS` tree on the guest. It includes
the x32 dynamic loader, libaes, libvdi, libc and shared FreeType. Keep
`TYPESHLF.PRG` and `TYPESHLF.RSC` together. TypeShelf browses the system fonts
in `\GEMSYS\FONTS` through userspace GDOS.

For the GUI smoke test, install QEMU, OVMF, mtools, dosfstools and the DejaVu
fonts. Build the pTOS test desktop and pass DejaVu Sans 2.37 to the test.

    cd ../pTOS
    make pc-x86_64-desktop-tests_defconfig
    make -j4 all x32-desktop-test
    cd ../TypeShelf
    make x32 PTOS=../pTOS
    python3 tests/emulator/x32.py --ptos ../pTOS \
        --ovmf-code /usr/share/OVMF/OVMF_CODE_4M.fd \
        --ovmf-vars /usr/share/OVMF/OVMF_VARS_4M.fd \
        --font /usr/share/fonts/truetype/dejavu/DejaVuSans.ttf

The test checks the DejaVu Sans pangram, family name and TrueType format label
against glyph masks, then verifies view changes, overlapping windows and clean
exit. Screenshots and the guest log are saved
under `build/emulator/x32/`. Override the firmware paths or pass `--qemu` for
another installation.

`make check-x86_64` is a compile-only portability check. It uses host `gcc` on
x86_64 Linux and `x86_64-elf-gcc` elsewhere. Use `X86_CC` to override the compiler.
