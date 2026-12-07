#!/usr/bin/env python3
"""Exercise TypeShelf on the native pTOS libaes desktop.

Reuses the pinned pTOS desktop test's PS/2 driver and private FAT disk fixture.
Requires the pTOS desktop-tests configuration and DejaVu Sans 2.37.
"""
import argparse
from hashlib import sha256
import importlib.util
import os
from pathlib import Path
import re
import shutil
import subprocess
import time
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]


def screen_region(guest, name, left, top, right, bottom):
    with (guest.output / (name + ".ppm")).open("rb") as frame:
        assert frame.readline().strip() == b"P6"
        width, height = map(int, frame.readline().split())
        assert frame.readline().strip() == b"255"
        pixels = frame.read()
    assert 0 <= left < right <= width and 0 <= top < bottom <= height
    assert len(pixels) == width * height * 3
    return b"".join(pixels[(y * width + left) * 3:(y * width + right) * 3]
                    for y in range(top, bottom))


def check_glyph_mask(guest, frame, region, expected, description):
    pixels = screen_region(guest, frame, *region)
    # Compare glyph shapes independently of minor changes in grayscale values.
    mask = bytes(value < 128 for value in pixels[::3])
    actual = sha256(mask).hexdigest()
    assert actual == expected, f"{description}: unexpected glyph mask {actual}"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ptos", type=Path, required=True)
    parser.add_argument("--qemu", default="qemu-system-x86_64")
    parser.add_argument("--ovmf-code", required=True)
    parser.add_argument("--ovmf-vars", required=True)
    parser.add_argument("--font", type=Path, required=True, help="Path to DejaVuSans.ttf (2.37)")
    parser.add_argument("--output", type=Path, default=ROOT / "build/emulator/x32")
    parser.add_argument("--timeout", type=int, default=180)
    args = parser.parse_args()
    args.ptos = args.ptos.resolve()
    args.output = args.output.resolve()
    args.ovmf_code = str(Path(args.ovmf_code).resolve())
    args.ovmf_vars = str(Path(args.ovmf_vars).resolve())
    if os.path.dirname(args.qemu):
        args.qemu = str(Path(args.qemu).resolve())
    args.font = args.font.resolve(strict=True)
    spec = importlib.util.spec_from_file_location(
        "ptos_desktop", args.ptos / "tests/x32_desktop/run.py")
    desktop = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(desktop)
    os.chdir(args.ptos)
    original_run = subprocess.run

    def stage(command, *positional, **keywords):
        # APPTEST retains the fixture's public desktop launch coordinates.
        if command[0] == "tools/mkhdisk.sh" and Path(command[1]).name == "system.img":
            folder = Path(command[3]).parent
            shutil.copy(ROOT / "build/x32/TYPESHLF.PRG", folder / "APPTEST.PRG")
            fonts = folder / "GEMSYS" / "FONTS"
            fonts.mkdir(exist_ok=True)
            shutil.copy(args.font, fonts / "FIXTURE.TTF")
            command = command + [str(ROOT / "build/x32/TYPESHLF.RSC")]
        return original_run(command, *positional, **keywords)

    with patch.object(desktop.subprocess, "run", side_effect=stage):
        guest = desktop.Guest(args.output, args)
    try:
        guest.ready(1)
        guest.move(34, 45)
        guest.double_click()
        guest.wait("x32 desktop window OPEN")
        guest.move(135, 8)
        time.sleep(0.25)
        guest.move(135, 44)
        guest.click()
        target_record = r"x32 desktop program TARGET (\d+) (\d+)\r?\n"
        text = guest.wait(target_record, regex=True)
        point = re.findall(target_record, text)[-1]
        guest.move(*map(int, point))
        guest.click()
        guest.key("ctrl-o")
        launch_record = r"x32 desktop LAUNCH (\d+) (?:C:\\)?APPTEST\.PRG\r?\n"
        text = guest.wait(launch_record, regex=True)
        pid = re.findall(launch_record, text)[-1]
        exited = "x32 desktop CH_EXIT " + pid + " "
        time.sleep(3)
        assert exited not in guest.text(), "TypeShelf exited during startup"
        guest.screenshot("startup")

        guest.key("ctrl-2")
        time.sleep(0.5)
        guest.screenshot("samples")
        # Reference masks come from the DejaVu Sans 2.37 specimen and list row
        # in the pinned 1280x800 pTOS desktop. The system bitmap font is first.
        check_glyph_mask(guest, "samples", (252, 277, 770, 303),
                         "3bc657391f6664d58976300f3236d5b1ee2998dc4bf4049489324f026ec249f6",
                         "DejaVu Sans pangram")
        guest.key("ctrl-3")
        time.sleep(0.5)
        guest.screenshot("list")
        check_glyph_mask(guest, "list", (264, 194, 354, 210),
                         "39ae11be0fe88d7dcefe2862ad79f61d35f255ee07be5214448c269989fae2df",
                         "DejaVu Sans family name")
        check_glyph_mask(guest, "list", (682, 194, 750, 210),
                         "6e243969e4ee3682e6b6737f940aaa6d347c93eacf515c3e2d734f1fd191a68f",
                         "TrueType format label")
        guest.key("ctrl-n")
        time.sleep(0.5)
        guest.screenshot("two-windows")
        overlap = (1043, 220, 1053, 240)
        background = screen_region(guest, "list", *overlap)
        assert screen_region(guest, "two-windows", *overlap) != background, "Second window was not drawn"
        guest.key("ctrl-w")
        time.sleep(0.5)
        guest.screenshot("closed-second")
        assert screen_region(guest, "closed-second", *overlap) == background, "Second window was not closed"
        assert exited not in guest.text(), "TypeShelf exited before Quit"
        guest.key("ctrl-q")
        text = guest.wait(exited + "0000")
        assert "process fault:" not in text, text[-3000:]
        assert text.count(exited) == 1, text[-3000:]
        guest.screenshot("exited")
        print("TypeShelf x32: scalable font listing and rendering, view/window shortcuts and clean exit passed")
    finally:
        guest.close()


if __name__ == "__main__":
    main()
