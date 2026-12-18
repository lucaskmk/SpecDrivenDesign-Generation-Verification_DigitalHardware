#!/usr/bin/env python3
"""Convert a RISC-V ELF (ROM at 0x0000_0000) to a 32-bit Quartus MIF file."""
from __future__ import annotations

import argparse
import struct
import subprocess
import tempfile
from pathlib import Path

OBJCOPY = Path("/home/soc/spec-riscv/.venv/bin/riscv64-unknown-elf-objcopy")


def elf_to_mif(elf_path: Path, mif_path: Path, depth_words: int = 16384) -> int:
    max_bytes = depth_words * 4
    with tempfile.TemporaryDirectory() as tmp:
        bin_path = Path(tmp) / "rom.bin"
        subprocess.run(
            [str(OBJCOPY), "-O", "binary", str(elf_path), str(bin_path)],
            check=True,
        )
        raw = bin_path.read_bytes()

    if len(raw) > max_bytes:
        raise ValueError(
            f"ROM image ({len(raw)} bytes) exceeds capacity ({max_bytes} bytes)"
        )

    # Pad to 4-byte boundary
    if len(raw) % 4 != 0:
        raw += b"\x00" * (4 - (len(raw) % 4))

    n_words = len(raw) // 4
    lines = [
        f"DEPTH = {depth_words};",
        "WIDTH = 32;",
        "ADDRESS_RADIX = HEX;",
        "DATA_RADIX = HEX;",
        "CONTENT",
        "BEGIN",
    ]
    for idx in range(n_words):
        word = struct.unpack_from("<I", raw, idx * 4)[0]
        lines.append(f"  {idx:04X} : {word:08X};")
    if n_words < depth_words:
        lines.append(f"  [{n_words:04X}..{depth_words - 1:04X}] : 00000000;")
    lines.append("END;")

    mif_path.parent.mkdir(parents=True, exist_ok=True)
    mif_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return len(raw)


def main() -> None:
    ap = argparse.ArgumentParser(description="Convert RISC-V ELF to Quartus 32-bit MIF.")
    ap.add_argument("elf", type=Path)
    ap.add_argument("mif", type=Path)
    ap.add_argument("--depth", type=int, default=16384, help="ROM depth in 32-bit words (default: 16384 = 64 KB)")
    args = ap.parse_args()
    nbytes = elf_to_mif(args.elf, args.mif, depth_words=args.depth)
    print(f"OK: {args.elf.name} -> {args.mif} ({nbytes} bytes / {args.depth * 4} bytes ROM)")


if __name__ == "__main__":
    main()
