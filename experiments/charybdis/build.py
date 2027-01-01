"""Build one Charybdis pair in an isolated folder using an existing ZMK workspace."""
import argparse
import hashlib
import os
from pathlib import Path
import shutil
import subprocess

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
MODULES = (
    "zmk-pmw3610-driver", "zmk-input-behavior-listener", "modules/hal/cmsis",
    "modules/hal/nordic", "modules/crypto/tinycrypt", "modules/debug/segger",
    "modules/lib/nanopb", "modules/msgs/zmk-studio-messages", "modules/lib/zcbor",
    "modules/lib/gui/lvgl",
)


def run(*cmd, **kwargs):
    subprocess.run(cmd, check=True, **kwargs)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workspace", type=Path, help="Zephyr, ZMK and the modules in MODULES")
    parser.add_argument("variant", choices=["base", "A", "B", "work", "aim", "aim-click",
                                            "linear1600", "linear-hold", "linear-hold-1200", "work2"])
    parser.add_argument("--stable", type=Path, help="Clean ZMK v0.3.0 source for work2")
    parser.add_argument("destination", type=Path, help="New directory for staging and UF2 files")
    args = parser.parse_args()
    ws = args.workspace.resolve()
    out = args.destination.resolve()
    mods = [ws / path for path in MODULES]
    if (args.variant == "work2") != bool(args.stable):
        parser.error("Use --stable only and always with work2")
    src = args.stable.resolve() if args.stable else ws / "zmk"
    if args.stable:
        # The local PMW3610 is connected directly to the central.
        mods.remove(ws / "zmk-input-behavior-listener")
    for path in [src / "app", ws / "zephyr", *mods]:
        if not path.is_dir():
            parser.error(f"Missing dependency {path}")
    callback = Path("app/src/split/bluetooth/central.c")
    expected = {callback: "ba30f41d0cfd82d6699fcbddc5d9826fccbc7f1fc5b8b00bda0c1595a98a6cf1"}
    if args.stable:
        expected = {
            callback: "c82daf9d0b9423264375edb224123857f6c8f7d210eda065b6330add77ac651a",
            Path("app/src/split/central.c"): "ec39904d28420f5cfd72a6814d97d137e4ba03ca6d17be76cda91e9c14e61f28",
        }
    for path, digest in expected.items():
        if hashlib.sha256((src / path).read_bytes()).hexdigest() != digest:
            parser.error(f"Unexpected ZMK source: {path}")
    if out == src or src in out.parents:
        parser.error("Destination must be outside ZMK sources")
    out.mkdir(parents=True, exist_ok=False)
    os.environ["ZEPHYR_BASE"] = str(ws / "zephyr")
    board = out / "hardware"
    shield = Path("boards/shields/charybdis-bt")
    cfg = out / "config"
    cfg.mkdir()
    shutil.copytree(REPO / "zephyr", board / "zephyr")
    shutil.copytree(REPO / shield, board / shield)
    shutil.copy2(REPO / "config/charybdis-layouts.dtsi", board / shield)
    for name in ("charybdis.conf", "charybdis_left.conf", "charybdis_right.conf", "charybdis.keymap"):
        shutil.copy2(REPO / "config" / name, cfg / name)

    if args.variant == "A":
        conf = cfg / "charybdis.conf"
        data = conf.read_bytes()
        if data.count(b"CONFIG_ZMK_SLEEP=y") != 1:
            parser.error("Expected exactly one enabled sleep setting")
        conf.write_bytes(data.replace(b"CONFIG_ZMK_SLEEP=y", b"CONFIG_ZMK_SLEEP=n"))
    if args.variant in ("B", "work2"):
        shutil.copytree(src, out / "zmk-bt", ignore=shutil.ignore_patterns(".git", "build"))
        src = out / "zmk-bt"
        patch = "next/zmk-v0.3.0.patch" if args.stable else "zmk-split-disconnect.patch"
        run("patch", "-p1", "-i", HERE / patch, cwd=src)
    if args.variant in ("work", "work2"):
        keymap = "next/work2.keymap" if args.stable else "work.keymap"
        shutil.copy2(HERE / keymap, cfg / "charybdis.keymap")
    hold = args.variant in ("linear-hold", "linear-hold-1200")
    if hold or args.variant in ("aim-click", "linear1600"):
        # Preserve left thumb clicks during the 500 ms automatic mouse layer.
        keymap = cfg / "charybdis.keymap"
        head, marker, mouse = keymap.read_text().partition("        MOUSE {")
        layer, end, rest = mouse.partition(">;")
        if not marker or not end or layer.count("&mo NAV") != 1 or layer.count("&tog MOUSE") != 1:
            parser.error("Unexpected MOUSE layer. Check the two left thumb positions.")
        layer = layer.replace("&mo NAV", "&mkp LCLK").replace("&tog MOUSE", "&mkp RCLK")
        keymap.write_text(head + marker + layer + end + rest)
    if hold:
        run("patch", "-p1", "-i", HERE / "next/precision-hold.patch", cwd=cfg)
    fragments = {"work": "work-right.overlay", "work2": "next/work2.overlay",
                 "linear1600": "next/linear1600.overlay", "aim": "next/aim.overlay",
                 "aim-click": "next/aim.overlay"}
    fragment = fragments.get("linear1600" if hold else args.variant)
    if fragment:
        with (board / shield / "charybdis_right.overlay").open("ab") as overlay:
            overlay.write((HERE / fragment).read_bytes())
            if args.variant == "linear-hold-1200":
                overlay.write((HERE / "next/linear1200.overlay").read_bytes())

    # macOS can spell the same workspace as /tmp and /private/tmp. Keep the CI
    # __FILE__ prefix in Zephyr assertion strings under either spelling.
    prefix = out / "prefix.cmake"
    prefix.write_text('''if(TARGET zephyr_interface AND PROJECT_NAME STREQUAL "zmk")
  get_filename_component(workspace "${ZEPHYR_BASE}" DIRECTORY)
  zephyr_compile_options("-fmacro-prefix-map=${workspace}=WEST_TOPDIR")
endif()
''')
    for side in ("right", "left"):
        build_dir = out / side
        run("cmake", "-GNinja", "-S", src / "app", "-B", build_dir,
            f"-DCMAKE_PROJECT_INCLUDE={prefix}", "-DBUILD_VERSION=dacab4875df7",
            "-DBOARD=nice_nano_v2", f"-DSHIELD=charybdis_{side}", f"-DZMK_CONFIG={cfg}",
            f"-DZMK_EXTRA_MODULES={board}", "-DZEPHYR_MODULES=" + ";".join(map(str, mods)),
            f"-DZephyr_DIR={ws}/zephyr/share/zephyr-package/cmake",
            f"-DUSER_CACHE_DIR={out}/cache",
            *(["-DSNIPPET=studio-rpc-usb-uart"] if side == "right" else []))
        run("cmake", "--build", build_dir, "-j8")
        shutil.copy2(build_dir / "zephyr/zmk.uf2", out / f"{args.variant}_{side.upper()}.uf2")


if __name__ == "__main__":
    main()
