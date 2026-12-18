#!/usr/bin/env python3
"""Gera o diagrama vetorial (SVG) da arquitetura Golden Top-Level DE5a-Net (SpecHDL)."""
from __future__ import annotations

import html
import xml.etree.ElementTree as ET
from pathlib import Path

W, H = 1520, 980


def esc(text: str) -> str:
    return html.escape(text, quote=True)


def text_el(
    x: float,
    y: float,
    txt: str,
    *,
    size: int = 12,
    weight: str = "400",
    fill: str = "#1e293b",
    anchor: str = "start",
    mono: bool = False,
    letter_spacing: str | None = None,
) -> str:
    fam = (
        "JetBrains Mono,Fira Code,DejaVu Sans Mono,monospace"
        if mono
        else "Inter,DejaVu Sans,Arial,sans-serif"
    )
    ls = f' letter-spacing="{letter_spacing}"' if letter_spacing else ""
    return (
        f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-family="{fam}" '
        f'font-size="{size}" font-weight="{weight}" fill="{fill}"{ls}>{esc(txt)}</text>'
    )


def box(
    x: float,
    y: float,
    w: float,
    h: float,
    *,
    fill: str = "#ffffff",
    stroke: str = "#94a3b8",
    sw: float = 1.6,
    rx: float = 10,
    dash: str | None = None,
    shadow: bool = True,
) -> str:
    ds = f' stroke-dasharray="{dash}"' if dash else ""
    flt = ' filter="url(#shadow)"' if shadow else ""
    return (
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" '
        f'fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{ds}{flt}/>'
    )


def pill(
    x: float,
    y: float,
    w: float,
    h: float,
    label: str,
    *,
    bg: str = "#eff6ff",
    fg: str = "#1d4ed8",
    border: str = "#bfdbfe",
    size: int = 11,
) -> str:
    return (
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{h/2:.1f}" '
        f'fill="{bg}" stroke="{border}" stroke-width="1"/>'
        + text_el(x + w / 2, y + h / 2 + size * 0.35, label, size=size, weight="700", fill=fg, anchor="middle")
    )


def arrow(
    pts: list[tuple[float, float]],
    *,
    color: str = "#334155",
    sw: float = 2.0,
    marker: str = "arr-slate",
    dash: str | None = None,
    start_marker: str | None = None,
) -> str:
    d = "M " + " L ".join(f"{px:.1f},{py:.1f}" for px, py in pts)
    ds = f' stroke-dasharray="{dash}"' if dash else ""
    ms = f' marker-start="url(#{start_marker})"' if start_marker else ""
    me = f' marker-end="url(#{marker})"' if marker else ""
    return f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{sw}" stroke-linejoin="round" stroke-linecap="round"{ds}{ms}{me}/>'


def build_svg() -> str:
    parts: list[str] = []
    parts.append(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">'
    )

    # Defs: markers, gradients, drop shadow
    parts.append(
        """<defs>
  <filter id="shadow" x="-5%" y="-5%" width="112%" height="116%">
    <feDropShadow dx="0" dy="2" stdDeviation="3" flood-color="#0f172a" flood-opacity="0.07"/>
  </filter>
  <linearGradient id="hdr-grad" x1="0" y1="0" x2="1" y2="0">
    <stop offset="0%" stop-color="#0f172a"/>
    <stop offset="100%" stop-color="#1e3a5f"/>
  </linearGradient>
  <linearGradient id="dut-grad" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0%" stop-color="#eef2ff"/>
    <stop offset="100%" stop-color="#e0e7ff"/>
  </linearGradient>
  <marker id="arr-slate" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
    <path d="M 0 1.2 L 9 5 L 0 8.8 z" fill="#334155"/>
  </marker>
  <marker id="arr-blue" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
    <path d="M 0 1.2 L 9 5 L 0 8.8 z" fill="#2563eb"/>
  </marker>
  <marker id="arr-amber" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
    <path d="M 0 1.2 L 9 5 L 0 8.8 z" fill="#d97706"/>
  </marker>
  <marker id="arr-emerald" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
    <path d="M 0 1.2 L 9 5 L 0 8.8 z" fill="#059669"/>
  </marker>
  <marker id="arr-purple" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
    <path d="M 0 1.2 L 9 5 L 0 8.8 z" fill="#7c3aed"/>
  </marker>
  <marker id="arr-rose" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
    <path d="M 0 1.2 L 9 5 L 0 8.8 z" fill="#e11d48"/>
  </marker>
</defs>"""
    )

    # Background
    parts.append(f'<rect x="0" y="0" width="{W}" height="{H}" fill="#f8fafc"/>')

    # Header bar
    parts.append(f'<rect x="0" y="0" width="{W}" height="74" fill="url(#hdr-grad)"/>')
    parts.append(
        text_el(
            32,
            32,
            "SpecHDL Golden Top-Level — Arquitetura em Hardware na DE5a-Net (Intel Arria 10)",
            size=20,
            weight="700",
            fill="#ffffff",
        )
    )
    parts.append(
        text_el(
            32,
            56,
            "Device: 10AX115N2F45E1SG  •  Quartus 19.1 Standard  •  Memória M20K @ 50 MHz + CPU @ 50/N MHz (zero PLL)  •  100% JTAG (--update_mif + ISSP + RAM Readback)",
            size=12,
            weight="400",
            fill="#cbd5e1",
        )
    )
    parts.append(pill(W - 226, 22, 194, 30, "COMPATÍVEL: ETAPAS 1 A 5", bg="#0ea5e9", fg="#ffffff", border="#38bdf8", size=11))

    # =========================================================================
    # OUTER FPGA BOUNDARY (Arria 10)
    # =========================================================================
    parts.append(
        box(
            26,
            92,
            1080,
            596,
            fill="#ffffff",
            stroke="#334155",
            sw=2.0,
            rx=14,
            dash="8 5",
            shadow=False,
        )
    )
    parts.append(
        text_el(
            44,
            116,
            "FPGA ARRIA 10  —  de5a_spechdl_top.vhd  (Golden Top-Level Único)",
            size=13,
            weight="700",
            fill="#0f172a",
            letter_spacing="0.4",
        )
    )
    parts.append(pill(926, 98, 166, 24, "M20K usados: ~1.9%", bg="#ecfdf5", fg="#047857", border="#a7f3d0", size=10))

    # =========================================================================
    # HOST / JTAG PANEL (RIGHT COLUMN)
    # =========================================================================
    parts.append(
        box(
            1132,
            92,
            362,
            596,
            fill="#faf5ff",
            stroke="#7c3aed",
            sw=1.8,
            rx=14,
            dash="6 4",
            shadow=False,
        )
    )
    parts.append(
        text_el(
            1150,
            116,
            "HOST LINUX  —  Fluxo JTAG (Terminal)",
            size=13,
            weight="700",
            fill="#5b21b6",
            letter_spacing="0.3",
        )
    )

    # Host Box 1: Build & Update MIF
    parts.append(box(1150, 136, 326, 174, fill="#ffffff", stroke="#a78bfa", sw=1.5, rx=10))
    parts.append(text_el(1166, 158, "1. Troca Rápida de Programa (sem recompilar)", size=12, weight="700", fill="#5b21b6"))
    parts.append(text_el(1166, 179, "crt0_fpga.S + CoreMark (C) -> ELF -> program_rom.mif", size=11, fill="#475569"))
    parts.append(box(1164, 190, 298, 76, fill="#0f172a", stroke="#334155", sw=1.0, rx=6, shadow=False))
    parts.append(text_el(1174, 210, "$ elf2mif.py coremark.elf program_rom.mif", size=10, fill="#38bdf8", mono=True))
    parts.append(text_el(1174, 228, "$ quartus_cdb --update_mif de5a_spechdl", size=10, fill="#a7f3d0", mono=True))
    parts.append(text_el(1174, 246, "$ quartus_asm de5a_spechdl   # ~15-20 s", size=10, fill="#a7f3d0", mono=True))
    parts.append(text_el(1174, 260, "$ quartus_pgm -m jtag -c 1 -o p;...sof", size=10, fill="#fde68a", mono=True))
    parts.append(text_el(1166, 286, "Atualiza ROMI + ROMD juntos no .sof (mesmo .mif)", size=10, weight="600", fill="#6d28d9"))
    parts.append(text_el(1166, 301, "ou troca ao vivo em ~1 s via quartus_stp", size=10, fill="#64748b"))

    # Host Box 2: ISSP Remote Control & Live Telemetry
    parts.append(box(1150, 330, 326, 154, fill="#ffffff", stroke="#a78bfa", sw=1.5, rx=10))
    parts.append(text_el(1166, 352, "2. Controle & Telemetria (quartus_stp)", size=12, weight="700", fill="#5b21b6"))
    parts.append(text_el(1166, 374, "• ISSP Source[0]: jtag_rst (reseta CPU remoto)", size=11, fill="#334155"))
    parts.append(text_el(1166, 394, "• ISSP Probes (leitura em tempo real):", size=11, fill="#334155"))
    parts.append(text_el(1182, 412, "status (RUN/PASS/FAIL), tohost, last_pc", size=10, fill="#475569", mono=True))
    parts.append(text_el(1182, 428, "hw_cycles[31:0] (ciclos exatos de clk_cpu)", size=10, fill="#475569", mono=True))
    parts.append(text_el(1166, 452, "• RAM0 Readback (read_content_from_memory):", size=11, fill="#334155"))
    parts.append(text_el(1182, 470, "lê coremark_crcs[0..4] em 0x0001_0000", size=10, fill="#047857", mono=True))

    # Host Box 3: Board I/O & Swap Script
    parts.append(box(1150, 504, 326, 166, fill="#ffffff", stroke="#cbd5e1", sw=1.5, rx=10))
    parts.append(text_el(1166, 526, "3. Troca de CPU (1 comando)", size=12, weight="700", fill="#0f172a"))
    parts.append(box(1164, 538, 298, 46, fill="#0f172a", stroke="#334155", sw=1.0, rx=6, shadow=False))
    parts.append(text_el(1174, 557, "$ build_cpu.sh experimentos/<cpu_dir>", size=10, fill="#38bdf8", mono=True))
    parts.append(text_el(1174, 574, "$ verify_hw.py --expected-ghdl 359998", size=10, fill="#a7f3d0", mono=True))
    parts.append(text_el(1166, 604, "Relatório gerado automaticamente:", size=11, weight="600", fill="#334155"))
    parts.append(text_el(1166, 622, "✓ 5/5 CRCs CoreMark validados no silício", size=11, fill="#059669"))
    parts.append(text_el(1166, 640, "✓ Ciclos FPGA vs. Ciclos GHDL (1:1)", size=11, fill="#059669"))
    parts.append(text_el(1166, 658, "✓ Fmax / ALMs / DSPs Arria 10 (Quartus 19.1)", size=11, fill="#059669"))

    # =========================================================================
    # INSIDE FPGA: CLOCK & RESET BLOCK (TOP-LEFT)
    # =========================================================================
    parts.append(box(46, 136, 260, 174, fill="#fffbeb", stroke="#f59e0b", sw=1.8, rx=10))
    parts.append(text_el(60, 158, "Clock & Reset (Zero PLL)", size=13, weight="700", fill="#b45309"))
    parts.append(text_el(60, 179, "CLK_50_B3D (PIN_AN7): 50 MHz", size=11, weight="600", fill="#78350f", mono=True))
    parts.append(text_el(60, 198, "→ clk_mem = 50 MHz (direto p/ M20K)", size=11, fill="#334155"))
    parts.append(text_el(60, 217, "→ Divisor síncrono ÷N (N = 4 ou 8):", size=11, fill="#334155"))
    parts.append(text_el(72, 235, "clk_cpu = 6.25 MHz (÷8) ou 12.5 MHz", size=10, fill="#b45309", mono=True))
    parts.append(text_el(72, 252, "commit_en = '1' só em tick = N-1", size=10, fill="#b45309", mono=True))
    parts.append(text_el(60, 274, "CPU_RESET_n (PIN_AP24) + jtag_rst:", size=11, fill="#334155"))
    parts.append(text_el(72, 293, "rst_eff (ativo alto, sincronizado)", size=10, fill="#9f1239", mono=True))

    # =========================================================================
    # INSIDE FPGA: ISSP BLOCK (BOTTOM-LEFT)
    # =========================================================================
    parts.append(box(46, 540, 260, 128, fill="#f5f3ff", stroke="#7c3aed", sw=1.8, rx=10))
    parts.append(text_el(60, 562, "ISSP IP (altsource_probe)", size=12, weight="700", fill="#5b21b6"))
    parts.append(text_el(60, 583, "JTAG Bridge interno (inst: CTRL)", size=10, fill="#6d28d9", mono=True))
    parts.append(text_el(60, 604, "Source[0]: jtag_rst (reset remoto)", size=11, fill="#334155"))
    parts.append(text_el(60, 623, "Probe[127:0]:", size=11, weight="600", fill="#334155"))
    parts.append(text_el(70, 641, "status, tohost, hw_cycles, last_pc", size=10, fill="#475569", mono=True))
    parts.append(text_el(60, 658, "LED[3:0] + HEX0/HEX1 (status local)", size=10, fill="#64748b"))

    # =========================================================================
    # INSIDE FPGA: DUT — ENTITY CPU (CENTER-LEFT)
    # =========================================================================
    parts.append(box(46, 336, 260, 182, fill="url(#dut-grad)", stroke="#4338ca", sw=2.4, rx=12))
    parts.append(pill(194, 344, 102, 22, "PLUG & PLAY", bg="#4338ca", fg="#ffffff", border="#4338ca", size=10))
    parts.append(text_el(60, 360, "entity cpu  (DUT)", size=14, weight="700", fill="#1e1b4b"))
    parts.append(text_el(60, 380, "Qualquer CPU SpecHDL sem alterações", size=10, fill="#3730a3"))
    parts.append(text_el(60, 396, "(Etapas 1–5: monociclo ou pipe5 + FPU)", size=10, fill="#4338ca"))
    parts.append(box(58, 408, 236, 98, fill="#ffffff", stroke="#c7d2fe", sw=1.0, rx=6, shadow=False))
    parts.append(text_el(68, 425, "in:  clk, rst", size=10, fill="#334155", mono=True))
    parts.append(text_el(68, 442, "out: instr_addr(31:0)", size=10, fill="#1d4ed8", mono=True))
    parts.append(text_el(68, 459, "in:  instr_data(31:0)", size=10, fill="#1d4ed8", mono=True))
    parts.append(text_el(68, 476, "out: data_addr, data_write, width", size=10, fill="#047857", mono=True))
    parts.append(text_el(68, 493, "out: data_write_data  in: read_data", size=10, fill="#047857", mono=True))

    # =========================================================================
    # INSIDE FPGA: INSTRUCTION ROM (TOP-RIGHT)
    # =========================================================================
    parts.append(box(390, 136, 342, 160, fill="#eff6ff", stroke="#2563eb", sw=1.8, rx=10))
    parts.append(pill(626, 144, 96, 22, "M20K @ 50MHz", bg="#dbeafe", fg="#1d4ed8", border="#93c5fd", size=10))
    parts.append(text_el(404, 160, "ROM_I IP (64 KB, 2-Port)", size=13, weight="700", fill="#1e40af"))
    parts.append(text_el(404, 180, "altsyncram  •  INIT: program_rom.mif", size=10, fill="#1d4ed8", mono=True))
    parts.append(text_el(404, 197, "ENABLE_RUNTIME_MOD=YES  (INST: ROMI)", size=10, weight="600", fill="#7c3aed", mono=True))
    parts.append(text_el(404, 218, "• Porta A lê word(pc[15:2])", size=11, fill="#334155"))
    parts.append(text_el(404, 236, "• Porta B lê word(pc[15:2] + 1)", size=11, fill="#334155"))
    parts.append(text_el(404, 256, "• Mux 16-bit de alinhamento (Extensão C):", size=11, weight="600", fill="#1e3a8a"))
    parts.append(text_el(414, 274, "pc[1]='0' → q_a  |  '1' → q_b(15:0)&q_a(31:16)", size=10, fill="#1e40af", mono=True))
    parts.append(text_el(404, 290, "Suporta RV32I/M/B e instruções 16b/32b desalinhadas", size=10, fill="#64748b"))

    # =========================================================================
    # INSIDE FPGA: CPU BUS BRIDGE (CENTER)
    # =========================================================================
    parts.append(box(390, 336, 270, 182, fill="#ecfdf5", stroke="#059669", sw=1.8, rx=10))
    parts.append(text_el(404, 360, "cpu_bus_bridge.vhd", size=13, weight="700", fill="#065f46"))
    parts.append(text_el(404, 380, "Decodificador & Alinhador de Bytes", size=11, fill="#047857"))
    parts.append(text_el(404, 404, "• 0x0000_0000..FFFF → ROM_D", size=11, fill="#334155", mono=True))
    parts.append(text_el(404, 424, "• 0x0001_0000..FFFF → RAM0", size=11, fill="#334155", mono=True))
    parts.append(text_el(404, 444, "• 0x0002_0000..001F → MMIO", size=11, fill="#334155", mono=True))
    parts.append(text_el(404, 468, "• Store SB/SH/SW: desloca bytes e", size=11, fill="#334155"))
    parts.append(text_el(414, 485, "gera byteena_a(3:0) + wren_a", size=10, fill="#065f46", mono=True))
    parts.append(text_el(414, 502, "wren_a = data_write AND commit_en", size=10, weight="700", fill="#b45309", mono=True))

    # =========================================================================
    # INSIDE FPGA: ROM_D, RAM0, MMIO (RIGHT COLUMN INSIDE FPGA)
    # =========================================================================
    # ROM_D
    parts.append(box(760, 136, 326, 146, fill="#eff6ff", stroke="#2563eb", sw=1.8, rx=10))
    parts.append(pill(982, 144, 94, 22, "M20K @ 50MHz", bg="#dbeafe", fg="#1d4ed8", border="#93c5fd", size=10))
    parts.append(text_el(774, 160, "ROM_D IP (64 KB, 1-Port)", size=13, weight="700", fill="#1e40af"))
    parts.append(text_el(774, 180, "INIT: mesmo program_rom.mif", size=10, fill="#1d4ed8", mono=True))
    parts.append(text_el(774, 197, "ENABLE_RUNTIME_MOD=YES  (INST: ROMD)", size=10, weight="600", fill="#7c3aed", mono=True))
    parts.append(text_el(774, 219, "• Leitura de .rodata (constantes/strings)", size=11, fill="#334155"))
    parts.append(text_el(774, 238, "• Fonte de .data (LMA) para crt0_fpga.S", size=11, fill="#334155"))
    parts.append(text_el(774, 258, "• Atualizada junto com ROM_I no --update_mif", size=10, fill="#64748b"))

    # RAM0
    parts.append(box(760, 304, 326, 184, fill="#f0fdf4", stroke="#16a34a", sw=1.8, rx=10))
    parts.append(pill(982, 312, 94, 22, "M20K @ 50MHz", bg="#dcfce7", fg="#15803d", border="#86efac", size=10))
    parts.append(text_el(774, 328, "RAM0 IP (64 KB, 2-Port)", size=13, weight="700", fill="#166534"))
    parts.append(text_el(774, 348, "altsyncram DUAL_PORT + byteena_a(3:0)", size=10, fill="#15803d", mono=True))
    parts.append(text_el(774, 365, "ENABLE_RUNTIME_MOD=YES  (INST: RAM0)", size=10, weight="600", fill="#7c3aed", mono=True))
    parts.append(text_el(774, 387, "• Porta A (escrita): 50 MHz, wren em commit_en", size=11, fill="#334155"))
    parts.append(text_el(774, 406, "• Porta B (leitura): 50 MHz contínua (32b)", size=11, fill="#334155"))
    parts.append(text_el(774, 428, "• 0x0001_0000: result_mailbox (5 CRCs + status)", size=10, weight="600", fill="#047857", mono=True))
    parts.append(text_el(774, 446, "• .data (VMA), .bss, heap/stack (sp=0x00020000)", size=10, fill="#475569", mono=True))
    parts.append(text_el(774, 468, "• Lida via JTAG (quartus_stp) ao final do run", size=10, fill="#6d28d9"))

    # MMIO Telemetria
    parts.append(box(760, 510, 326, 158, fill="#fff1f2", stroke="#e11d48", sw=1.8, rx=10))
    parts.append(text_el(774, 534, "MMIO Telemetria (0x0002_0000)", size=13, weight="700", fill="#9f1239"))
    parts.append(text_el(774, 556, "• +0x00 / +0x04 : CYCLE_LO / CYCLE_HI (64b)", size=10, fill="#334155", mono=True))
    parts.append(text_el(774, 574, "• +0x08 : MARK (1=start, 2=stop contador)", size=10, fill="#334155", mono=True))
    parts.append(text_el(774, 592, "• +0x0C : TOHOST (1=PASS, 3=FAIL)", size=10, fill="#334155", mono=True))
    parts.append(text_el(774, 616, "Conta ciclos exatos de clk_cpu no silício", size=11, weight="600", fill="#be123c"))
    parts.append(text_el(774, 635, "e alimenta ISSP + LED[3:0] + HEX0/HEX1", size=11, fill="#475569"))
    parts.append(text_el(774, 654, "Zero dependência de CSR na CPU!", size=10, fill="#64748b"))

    # =========================================================================
    # INTERCONNECT ARROWS
    # =========================================================================
    # Clock/Reset -> CPU
    parts.append(arrow([(150, 310), (150, 336)], color="#d97706", sw=2.2, marker="arr-amber"))
    parts.append(text_el(158, 327, "clk_cpu, rst_eff", size=10, weight="600", fill="#b45309", mono=True))

    # Clock 50MHz & commit_en -> ROM_I / Bridge
    parts.append(arrow([(306, 175), (390, 175)], color="#d97706", sw=2.0, marker="arr-amber"))
    parts.append(text_el(348, 167, "50 MHz", size=10, weight="600", fill="#b45309", anchor="middle", mono=True))
    parts.append(arrow([(306, 252), (350, 252), (350, 360), (390, 360)], color="#d97706", sw=1.8, marker="arr-amber", dash="5 3"))
    parts.append(text_el(354, 304, "commit_en", size=9, weight="600", fill="#b45309", mono=True))

    # CPU <-> ROM_I (instr_addr / instr_data)
    parts.append(arrow([(270, 336), (270, 220), (390, 220)], color="#2563eb", sw=2.2, marker="arr-blue"))
    parts.append(text_el(330, 212, "instr_addr", size=10, weight="600", fill="#1d4ed8", anchor="middle", mono=True))
    parts.append(arrow([(390, 278), (324, 278), (324, 385), (306, 385)], color="#2563eb", sw=2.2, marker="arr-blue"))
    parts.append(text_el(355, 270, "instr_data", size=10, weight="600", fill="#1d4ed8", anchor="middle", mono=True))

    # CPU <-> Bus Bridge (data bus)
    parts.append(arrow([(306, 430), (390, 430)], color="#059669", sw=2.2, marker="arr-emerald"))
    parts.append(text_el(348, 422, "data_addr/wr", size=9, weight="600", fill="#047857", anchor="middle", mono=True))
    parts.append(arrow([(390, 470), (306, 470)], color="#059669", sw=2.2, marker="arr-emerald"))
    parts.append(text_el(348, 486, "data_read_data", size=9, weight="600", fill="#047857", anchor="middle", mono=True))

    # Bus Bridge -> ROM_D
    parts.append(arrow([(660, 366), (710, 366), (710, 220), (760, 220)], color="#2563eb", sw=2.0, marker="arr-blue", start_marker="arr-blue"))
    parts.append(text_el(704, 286, "ROM_D", size=10, weight="600", fill="#1d4ed8", anchor="end", mono=True))

    # Bus Bridge <-> RAM0
    parts.append(arrow([(660, 418), (760, 418)], color="#059669", sw=2.2, marker="arr-emerald", start_marker="arr-emerald"))
    parts.append(text_el(710, 410, "wr + rd", size=10, weight="600", fill="#047857", anchor="middle", mono=True))

    # Bus Bridge <-> MMIO
    parts.append(arrow([(660, 480), (710, 480), (710, 560), (760, 560)], color="#e11d48", sw=2.0, marker="arr-rose", start_marker="arr-rose"))
    parts.append(text_el(704, 540, "MMIO", size=10, weight="600", fill="#be123c", anchor="end", mono=True))

    # MMIO -> ISSP (telemetry probes)
    parts.append(arrow([(760, 624), (306, 624)], color="#7c3aed", sw=2.0, marker="arr-purple"))
    parts.append(text_el(533, 616, "status, tohost, hw_cycles, last_pc  →  ISSP Probes", size=10, weight="600", fill="#6d28d9", anchor="middle", mono=True))

    # ISSP -> Clock/Reset (jtag_rst)
    parts.append(arrow([(46, 595), (34, 595), (34, 280), (46, 280)], color="#7c3aed", sw=1.8, marker="arr-purple", dash="4 3"))

    # JTAG links between Host and FPGA
    parts.append(arrow([(1150, 220), (1086, 220)], color="#7c3aed", sw=2.2, marker="arr-purple", dash="6 3"))
    parts.append(text_el(1118, 211, "JTAG", size=9, weight="700", fill="#6d28d9", anchor="middle"))
    parts.append(arrow([(1150, 405), (1086, 405)], color="#7c3aed", sw=2.2, marker="arr-purple", start_marker="arr-purple", dash="6 3"))
    parts.append(text_el(1118, 396, "RAM0", size=9, weight="700", fill="#6d28d9", anchor="middle"))
    parts.append(arrow([(1150, 458), (1116, 458), (1116, 678), (176, 678), (176, 668)], color="#7c3aed", sw=1.8, marker="arr-purple", start_marker="arr-purple", dash="6 3"))
    parts.append(text_el(640, 672, "JTAG Hub (ISSP: jtag_rst + telemetria ao vivo)", size=10, weight="600", fill="#6d28d9", anchor="middle"))

    # =========================================================================
    # BOTTOM STRIP: TIMING DIAGRAM (LEFT) + MEMORY MAP & CRT0 (RIGHT)
    # =========================================================================
    # 1) Timing Diagram Box
    tx, ty, tw, th = 26, 706, 916, 250
    parts.append(box(tx, ty, tw, th, fill="#ffffff", stroke="#94a3b8", sw=1.6, rx=12))
    parts.append(text_el(tx + 18, ty + 26, "Diagrama de Temporização — 1 Ciclo da CPU = 8 Ticks de Memória (clk_mem = 50 MHz, clk_cpu = 6.25 MHz)", size=13, weight="700", fill="#0f172a"))
    parts.append(text_el(tx + 18, ty + 44, "Múltiplas leituras M20K garantem instr_data e data_read_data 100% estáveis antes da borda de subida da CPU (funciona em monociclo e pipeline 5 estágios).", size=11, fill="#475569"))

    # Timing grid
    gx0 = tx + 150
    step = 74  # 10 ticks shown (0..7, 0, 1)
    n_ticks = 10
    for i in range(n_ticks + 1):
        gx = gx0 + i * step
        parts.append(f'<line x1="{gx}" y1="{ty + 58}" x2="{gx}" y2="{ty + 232}" stroke="#e2e8f0" stroke-width="1" stroke-dasharray="3 3"/>')
    # Highlight tick 7 (commit window)
    parts.append(f'<rect x="{gx0 + 7*step}" y="{ty + 58}" width="{step}" height="174" fill="#fef3c7" fill-opacity="0.55"/>')

    # Tick labels
    tick_nums = [0, 1, 2, 3, 4, 5, 6, 7, 0, 1]
    parts.append(text_el(tx + 18, ty + 72, "tick (0..7)", size=10, weight="700", fill="#64748b", mono=True))
    for i, tn in enumerate(tick_nums):
        parts.append(text_el(gx0 + i * step + step / 2, ty + 72, str(tn), size=11, weight="700", fill="#b45309" if tn == 7 else "#334155", anchor="middle", mono=True))

    # Waveform 1: clk_mem (50 MHz)
    wy1 = ty + 102
    parts.append(text_el(tx + 18, wy1 - 2, "clk_mem (50M)", size=10, weight="700", fill="#d97706", mono=True))
    pts_cm: list[tuple[float, float]] = []
    for i in range(n_ticks):
        x0 = gx0 + i * step
        pts_cm.extend([(x0, wy1), (x0, wy1 - 16), (x0 + step / 2, wy1 - 16), (x0 + step / 2, wy1), (x0 + step, wy1)])
    parts.append(arrow(pts_cm, color="#d97706", sw=1.8, marker=""))

    # Waveform 2: clk_cpu (6.25 MHz)
    wy2 = ty + 136
    parts.append(text_el(tx + 18, wy2 - 2, "clk_cpu (6.25M)", size=10, weight="700", fill="#4338ca", mono=True))
    pts_cc = [
        (gx0, wy2),
        (gx0, wy2 - 18),
        (gx0 + 4 * step, wy2 - 18),
        (gx0 + 4 * step, wy2),
        (gx0 + 8 * step, wy2),
        (gx0 + 8 * step, wy2 - 18),
        (gx0 + 10 * step, wy2 - 18),
    ]
    parts.append(arrow(pts_cc, color="#4338ca", sw=2.2, marker=""))
    # Rising edge marker at tick 0 and tick 8
    parts.append(text_el(gx0 + 8 * step + 4, wy2 - 20, "próximo ciclo CPU", size=9, weight="700", fill="#4338ca"))

    # Waveform 3: ROM / CPU / RAM pipeline activity bar
    wy3 = ty + 154
    parts.append(text_el(tx + 18, wy3 + 16, "ROM / CPU / RAM", size=10, weight="700", fill="#0f172a", mono=True))
    # Segment 0: PC atualiza
    parts.append(box(gx0 + 2, wy3, step - 4, 24, fill="#e0e7ff", stroke="#4338ca", sw=1.2, rx=4, shadow=False))
    parts.append(text_el(gx0 + step / 2, wy3 + 16, "PC novo", size=9, weight="700", fill="#312e81", anchor="middle"))
    # Segment 1: ROM_I lê instr_data
    parts.append(box(gx0 + step + 2, wy3, step - 4, 24, fill="#dbeafe", stroke="#2563eb", sw=1.2, rx=4, shadow=False))
    parts.append(text_el(gx0 + 1.5 * step, wy3 + 16, "ROM_I ok", size=9, weight="700", fill="#1e40af", anchor="middle"))
    # Segment 2-3: Decode + ALU -> data_addr
    parts.append(box(gx0 + 2 * step + 2, wy3, 2 * step - 4, 24, fill="#f1f5f9", stroke="#64748b", sw=1.2, rx=4, shadow=False))
    parts.append(text_el(gx0 + 3 * step, wy3 + 16, "Decode + ALU → data_addr", size=9, weight="600", fill="#334155", anchor="middle"))
    # Segment 4-6: RAM0/ROM_D lê data_read_data estável
    parts.append(box(gx0 + 4 * step + 2, wy3, 3 * step - 4, 24, fill="#dcfce7", stroke="#16a34a", sw=1.2, rx=4, shadow=False))
    parts.append(text_el(gx0 + 5.5 * step, wy3 + 16, "RAM0/ROM_D → data_read_data estável", size=9, weight="700", fill="#166534", anchor="middle"))
    # Segment 7: Commit store
    parts.append(box(gx0 + 7 * step + 2, wy3, step - 4, 24, fill="#fde68a", stroke="#d97706", sw=1.4, rx=4, shadow=False))
    parts.append(text_el(gx0 + 7.5 * step, wy3 + 16, "Commit", size=9, weight="700", fill="#92400e", anchor="middle"))
    # Segment 8-9: próximo ciclo
    parts.append(box(gx0 + 8 * step + 2, wy3, 2 * step - 4, 24, fill="#e0e7ff", stroke="#4338ca", sw=1.0, rx=4, shadow=False))
    parts.append(text_el(gx0 + 9 * step, wy3 + 16, "PC+4 / Fetch", size=9, weight="600", fill="#312e81", anchor="middle"))

    # Waveform 4: commit_en (wren gate)
    wy4 = ty + 216
    parts.append(text_el(tx + 18, wy4 - 2, "commit_en (wr)", size=10, weight="700", fill="#b45309", mono=True))
    pts_ce = [
        (gx0, wy4),
        (gx0 + 7 * step, wy4),
        (gx0 + 7 * step, wy4 - 16),
        (gx0 + 8 * step, wy4 - 16),
        (gx0 + 8 * step, wy4),
        (gx0 + 10 * step, wy4),
    ]
    parts.append(arrow(pts_ce, color="#b45309", sw=2.2, marker=""))
    parts.append(text_el(gx0 + 7 * step - 6, wy4 - 5, "wren_a = data_write AND commit_en (1 escrita exata/ciclo)", size=10, weight="600", fill="#92400e", anchor="end"))

    # 2) Memory Map & crt0_fpga.S Box (BOTTOM-RIGHT)
    mx, my, mw, mh = 964, 706, 530, 250
    parts.append(box(mx, my, mw, mh, fill="#ffffff", stroke="#94a3b8", sw=1.6, rx=12))
    parts.append(text_el(mx + 18, my + 26, "Mapa de Memória & Sequência de Boot (crt0_fpga.S)", size=13, weight="700", fill="#0f172a"))

    # Memory map visual stack (left side inside box)
    parts.append(box(mx + 18, my + 44, 224, 58, fill="#eff6ff", stroke="#2563eb", sw=1.4, rx=6, shadow=False))
    parts.append(text_el(mx + 28, my + 63, "0x0000_0000 – 0x0000_FFFF", size=10, weight="700", fill="#1e40af", mono=True))
    parts.append(text_el(mx + 28, my + 80, "ROM (64 KB): _start, .text,", size=10, fill="#334155"))
    parts.append(text_el(mx + 28, my + 94, ".rodata + LMA de .data", size=10, fill="#334155"))

    parts.append(box(mx + 18, my + 112, 224, 68, fill="#f0fdf4", stroke="#16a34a", sw=1.4, rx=6, shadow=False))
    parts.append(text_el(mx + 28, my + 131, "0x0001_0000 – 0x0001_FFFF", size=10, weight="700", fill="#166534", mono=True))
    parts.append(text_el(mx + 28, my + 148, "RAM (64 KB): mailbox (CRCs),", size=10, fill="#334155"))
    parts.append(text_el(mx + 28, my + 162, ".data (VMA), .bss, stack ↓", size=10, fill="#334155"))
    parts.append(text_el(mx + 28, my + 175, "(sp inicial = 0x0002_0000)", size=9, fill="#047857", mono=True))

    parts.append(box(mx + 18, my + 190, 224, 48, fill="#fff1f2", stroke="#e11d48", sw=1.4, rx=6, shadow=False))
    parts.append(text_el(mx + 28, my + 209, "0x0002_0000 – 0x0002_001F", size=10, weight="700", fill="#9f1239", mono=True))
    parts.append(text_el(mx + 28, my + 226, "MMIO: CYCLE, MARK, TOHOST", size=10, fill="#334155"))

    # crt0 steps (right side inside box)
    cx = mx + 260
    parts.append(text_el(cx, my + 56, "Boot RV32I puro (sem CSRs):", size=11, weight="700", fill="#0f172a"))
    steps = [
        ("1.", "PC = 0x0000_0000 (_start)"),
        ("2.", "sp ← 0x0002_0000 (topo RAM)"),
        ("3.", "Copia .data (ROM_D → RAM0)"),
        ("4.", "Zera .bss em RAM0"),
        ("5.", "Executa main() (CoreMark)"),
        ("6.", "MARK=1..2 mede hw_cycles"),
        ("7.", "Grava 5 CRCs em 0x0001_0000"),
        ("8.", "TOHOST ← 1 (PASS) / 3 (FAIL)"),
        ("9.", "Loop halt: jal zero, ."),
    ]
    for idx, (num, desc) in enumerate(steps):
        yy = my + 78 + idx * 19
        parts.append(text_el(cx, yy, num, size=10, weight="700", fill="#2563eb", mono=True))
        parts.append(text_el(cx + 20, yy, desc, size=10, fill="#334155"))

    parts.append("</svg>")
    svg = "\n".join(parts)
    # Validate well-formed XML
    ET.fromstring(svg)
    return svg


def main() -> None:
    out = Path(__file__).resolve().parent / "arquitetura_de5a_spechdl.svg"
    out.write_text(build_svg(), encoding="utf-8")
    print(f"SVG gerado e validado com sucesso: {out} ({out.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
