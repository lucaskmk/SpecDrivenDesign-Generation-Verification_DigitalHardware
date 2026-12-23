#!/usr/bin/env python3
"""Reset DE5a-Net CPU, upload Linux 6.18.7 NOMMU Image + DTB over JTAG-UART
(nios2-terminal) with clear live progress, and stream Linux console output.
"""
from __future__ import annotations

import pathlib
import struct
import subprocess
import sys
import threading
import time

NIOS2_TERM = "/opt/intelFPGA_standard/25.1std/quartus/bin/nios2-terminal"
QUARTUS_STP = "/opt/intelFPGA_standard/25.1std/quartus/bin/quartus_stp"
RESET_TCL = pathlib.Path("/tmp/reset_de5a.tcl")
IMAGE = pathlib.Path("/home/soc/spec-riscv/linux_nommu/out/images/Image")
DTB = pathlib.Path("/home/soc/spec-riscv/linux_nommu/out/images/de5a_spechdl.dtb")
LOG = pathlib.Path("/home/soc/spec-riscv/out/linux_hw_boot.log")
MAGIC = 0x4C494E58


def reset_cpu() -> None:
    RESET_TCL.write_text(
        'set hw [lindex [get_hardware_names] 0]\n'
        'set dev [lindex [get_device_names -hardware_name $hw] 0]\n'
        'start_insystem_source_probe -hardware_name $hw -device_name $dev\n'
        'write_source_data -instance_index 0 -value 1 -value_in_hex\n'
        'after 200\n'
        'write_source_data -instance_index 0 -value 0 -value_in_hex\n'
        'after 200\n'
        'end_insystem_source_probe\n'
    )
    print("[loader] Resetando CPU via ISSP...", flush=True)
    subprocess.run([QUARTUS_STP, "-t", str(RESET_TCL)], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def main() -> int:
    img = IMAGE.read_bytes()
    dtb = DTB.read_bytes()
    header = struct.pack("<III", MAGIC, len(img), len(dtb))
    print(f"[loader] Image={len(img):,} bytes ({len(img)/1024:.1f} KB), DTB={len(dtb):,} bytes", flush=True)

    reset_cpu()

    proc = subprocess.Popen(
        [NIOS2_TERM, "-c", "1", "--no-quit-on-ctrl-d"],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        bufsize=0,
    )
    assert proc.stdin is not None and proc.stdout is not None

    ready = threading.Event()
    booted = threading.Event()
    stop = threading.Event()

    def reader() -> None:
        buf = b""
        with LOG.open("wb") as lf:
            while not stop.is_set():
                ch = proc.stdout.read(1)
                if not ch:
                    break
                lf.write(ch)
                lf.flush()
                sys.stdout.buffer.write(ch)
                sys.stdout.buffer.flush()
                buf = (buf + ch)[-64:]
                if b"SpecHDL-BOOT ready" in buf:
                    ready.set()
                if b"BOOT!" in buf:
                    booted.set()

    t = threading.Thread(target=reader, daemon=True)
    t.start()

    print("[loader] Aguardando 'SpecHDL-BOOT ready'...", flush=True)
    if not ready.wait(timeout=15):
        print("[loader] ERRO: banner 'SpecHDL-BOOT ready' nao apareceu em 15s.", flush=True)
        stop.set()
        proc.terminate()
        return 1

    print("[loader] Enviando header (MAGIC=LINX, img_len, dtb_len)...", flush=True)
    proc.stdin.write(header)
    proc.stdin.flush()

    t0 = time.monotonic()
    last_log = t0
    chunk = 512
    sent = 0
    total = len(img)
    while sent < total:
        end = min(sent + chunk, total)
        proc.stdin.write(img[sent:end])
        proc.stdin.flush()
        sent = end
        now = time.monotonic()
        if sent == total or sent <= 2048 or (now - last_log) >= 2.0:
            dt = now - t0
            rate = (sent / 1024.0) / dt if dt > 0 else 0.0
            eta = ((total - sent) / 1024.0) / rate if rate > 0 else 0.0
            print(f"[loader] {sent:,}/{total:,} B ({100.0*sent/total:5.1f}%) | {rate:6.1f} KB/s | elapsed={dt:5.1f}s | ETA={eta:5.1f}s", flush=True)
            last_log = now

    print(f"[loader] Enviando DTB ({len(dtb)} B)...", flush=True)
    proc.stdin.write(dtb)
    proc.stdin.flush()
    print(f"[loader] Upload completo em {time.monotonic()-t0:.1f}s! Aguardando 'BOOT!' e mensagens do kernel Linux...", flush=True)

    if not booted.wait(timeout=20):
        print("[loader] AVISO: 'BOOT!' ainda nao apareceu apos 20s.", flush=True)

    try:
        proc.wait(timeout=180)
    except subprocess.TimeoutExpired:
        print("\n[loader] Fim da janela de captura (180s).", flush=True)
    finally:
        stop.set()
        proc.terminate()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
