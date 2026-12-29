"""Export the upstream sheng BootShim, optionally followed by its FD for kShimC."""
import argparse
from pathlib import Path
import tempfile
import tomllib

from unixnu.bootimg import compile_shim


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--uefi", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--fd", type=Path)
    args = parser.parse_args()
    uefi = args.uefi.resolve()
    config = tomllib.loads((uefi / "Resources/Configs/sheng.toml").read_text())
    fd = config["uefi_fd"]
    with tempfile.TemporaryDirectory() as tmp:
        shim = compile_shim(uefi, fd["base"], fd["size"],
                            config["boot_shim"]["requires_kernel_header"], Path(tmp))
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "BootShim.bin").write_bytes(shim)
    if args.fd:
        firmware = args.fd.read_bytes()
        if len(firmware) != fd["size"]:
            raise SystemExit("Firmware size differs from the sheng UEFI configuration")
        (args.out / "uefi-payload.bin").write_bytes(shim + firmware)


if __name__ == "__main__":
    main()
