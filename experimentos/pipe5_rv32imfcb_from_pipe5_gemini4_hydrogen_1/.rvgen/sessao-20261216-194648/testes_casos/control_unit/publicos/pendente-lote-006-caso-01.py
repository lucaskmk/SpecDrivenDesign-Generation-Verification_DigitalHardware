import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32imfcb_zicond_zicsr


OUTPUT_PORTS = (
    "alu_op",
    "alu_src_a",
    "alu_src_b",
    "reg_write",
    "wb_sel",
    "data_write",
    "data_width",
    "load_unsigned",
    "branch_op",
    "is_branch",
    "is_jal",
    "is_jalr",
    "fp_reg_write",
    "is_fp",
    "fpu_unit_sel",
    "fpu_op",
    "fp_uses_rm",
    "fp_sets_flags",
    "uses_rs1",
    "uses_rs2",
    "uses_fs1",
    "uses_fs2",
    "uses_fs3",
    "is_csr",
    "csr_op",
    "is_ecall",
    "is_ebreak",
    "is_mret",
    "is_illegal",
)

SCALAR_PORTS = {
    "alu_src_a",
    "reg_write",
    "data_write",
    "load_unsigned",
    "is_branch",
    "is_jal",
    "is_jalr",
    "fp_reg_write",
    "is_fp",
    "fp_uses_rm",
    "fp_sets_flags",
    "uses_rs1",
    "uses_rs2",
    "uses_fs1",
    "uses_fs2",
    "uses_fs3",
    "is_csr",
    "is_ecall",
    "is_ebreak",
    "is_mret",
    "is_illegal",
}


def _rv32f_expected(**overrides):
    expected = {
        "alu_op": 0x00,
        "alu_src_a": 0,
        "alu_src_b": 0x0,
        "reg_write": 0,
        "wb_sel": 0x0,
        "data_write": 0,
        "data_width": 0x0,
        "load_unsigned": 0,
        "branch_op": 0x0,
        "is_branch": 0,
        "is_jal": 0,
        "is_jalr": 0,
        "fp_reg_write": 0,
        "is_fp": 1,
        "fpu_unit_sel": 0x0,
        "fpu_op": 0x0,
        "fp_uses_rm": 0,
        "fp_sets_flags": 0,
        "uses_rs1": 0,
        "uses_rs2": 0,
        "uses_fs1": 0,
        "uses_fs2": 0,
        "uses_fs3": 0,
        "is_csr": 0,
        "csr_op": 0x0,
        "is_ecall": 0,
        "is_ebreak": 0,
        "is_mret": 0,
        "is_illegal": 0,
    }
    expected.update(overrides)
    return expected


def _fmt_port_val(port, val):
    if port in SCALAR_PORTS:
        return str(val)
    return f"0x{val:X}"


@cocotb.test()
async def test_control_unit_rv32f_decode_matrix(dut):
    """Verify purely combinational decoding of all 26 canonical RV32F instructions."""
    program = assemble_rv32imfcb_zicond_zicsr(
        "flw f5, 4(x10)\n"
        "fsw f19, 8(x10)\n"
        "fmadd.s f5, f10, f19, f27, dyn\n"
        "fmsub.s f5, f10, f19, f27, rne\n"
        "fnmsub.s f5, f10, f19, f27, rtz\n"
        "fnmadd.s f5, f10, f19, f27, rdn\n"
        "fadd.s f5, f10, f19, rup\n"
        "fsub.s f5, f10, f19, rmm\n"
        "fmul.s f5, f10, f19, dyn\n"
        "fdiv.s f5, f10, f19, rne\n"
        "fsqrt.s f5, f10, rtz\n"
        "fsgnj.s f5, f10, f19\n"
        "fsgnjn.s f5, f10, f19\n"
        "fsgnjx.s f5, f10, f19\n"
        "fmin.s f5, f10, f19\n"
        "fmax.s f5, f10, f19\n"
        "feq.s x5, f10, f19\n"
        "flt.s x5, f10, f19\n"
        "fle.s x5, f10, f19\n"
        "fcvt.w.s x5, f10, rdn\n"
        "fcvt.wu.s x5, f10, rup\n"
        "fcvt.s.w f5, x10, rmm\n"
        "fcvt.s.wu f5, x10, dyn\n"
        "fmv.x.w x5, f10\n"
        "fmv.w.x f5, x10\n"
        "fclass.s x5, f10"
    )

    specs = [
        (
            "FLW",
            _rv32f_expected(
                alu_src_b=0x1,
                wb_sel=0x1,
                data_width=0x2,
                fp_reg_write=1,
                uses_rs1=1,
            ),
        ),
        (
            "FSW",
            _rv32f_expected(
                alu_src_b=0x2,
                data_write=1,
                data_width=0x2,
                uses_rs1=1,
                uses_fs2=1,
            ),
        ),
        (
            "FMADD.S",
            _rv32f_expected(
                fp_reg_write=1,
                fpu_unit_sel=0x1,
                fpu_op=0x3,
                fp_uses_rm=1,
                fp_sets_flags=1,
                uses_fs1=1,
                uses_fs2=1,
                uses_fs3=1,
            ),
        ),
        (
            "FMSUB.S",
            _rv32f_expected(
                fp_reg_write=1,
                fpu_unit_sel=0x1,
                fpu_op=0x4,
                fp_uses_rm=1,
                fp_sets_flags=1,
                uses_fs1=1,
                uses_fs2=1,
                uses_fs3=1,
            ),
        ),
        (
            "FNMSUB.S",
            _rv32f_expected(
                fp_reg_write=1,
                fpu_unit_sel=0x1,
                fpu_op=0x5,
                fp_uses_rm=1,
                fp_sets_flags=1,
                uses_fs1=1,
                uses_fs2=1,
                uses_fs3=1,
            ),
        ),
        (
            "FNMADD.S",
            _rv32f_expected(
                fp_reg_write=1,
                fpu_unit_sel=0x1,
                fpu_op=0x6,
                fp_uses_rm=1,
                fp_sets_flags=1,
                uses_fs1=1,
                uses_fs2=1,
                uses_fs3=1,
            ),
        ),
        (
            "FADD.S",
            _rv32f_expected(
                fp_reg_write=1,
                fpu_unit_sel=0x1,
                fpu_op=0x0,
                fp_uses_rm=1,
                fp_sets_flags=1,
                uses_fs1=1,
                uses_fs2=1,
            ),
        ),
        (
            "FSUB.S",
            _rv32f_expected(
                fp_reg_write=1,
                fpu_unit_sel=0x1,
                fpu_op=0x1,
                fp_uses_rm=1,
                fp_sets_flags=1,
                uses_fs1=1,
                uses_fs2=1,
            ),
        ),
        (
            "FMUL.S",
            _rv32f_expected(
                fp_reg_write=1,
                fpu_unit_sel=0x1,
                fpu_op=0x2,
                fp_uses_rm=1,
                fp_sets_flags=1,
                uses_fs1=1,
                uses_fs2=1,
            ),
        ),
        (
            "FDIV.S",
            _rv32f_expected(
                fp_reg_write=1,
                fpu_unit_sel=0x2,
                fpu_op=0x0,
                fp_uses_rm=1,
                fp_sets_flags=1,
                uses_fs1=1,
                uses_fs2=1,
            ),
        ),
        (
            "FSQRT.S",
            _rv32f_expected(
                fp_reg_write=1,
                fpu_unit_sel=0x2,
                fpu_op=0x1,
                fp_uses_rm=1,
                fp_sets_flags=1,
                uses_fs1=1,
            ),
        ),
        (
            "FSGNJ.S",
            _rv32f_expected(
                fp_reg_write=1,
                fpu_unit_sel=0x3,
                fpu_op=0x0,
                uses_fs1=1,
                uses_fs2=1,
            ),
        ),
        (
            "FSGNJN.S",
            _rv32f_expected(
                fp_reg_write=1,
                fpu_unit_sel=0x3,
                fpu_op=0x1,
                uses_fs1=1,
                uses_fs2=1,
            ),
        ),
        (
            "FSGNJX.S",
            _rv32f_expected(
                fp_reg_write=1,
                fpu_unit_sel=0x3,
                fpu_op=0x2,
                uses_fs1=1,
                uses_fs2=1,
            ),
        ),
        (
            "FMIN.S",
            _rv32f_expected(
                fp_reg_write=1,
                fpu_unit_sel=0x3,
                fpu_op=0x3,
                fp_sets_flags=1,
                uses_fs1=1,
                uses_fs2=1,
            ),
        ),
        (
            "FMAX.S",
            _rv32f_expected(
                fp_reg_write=1,
                fpu_unit_sel=0x3,
                fpu_op=0x4,
                fp_sets_flags=1,
                uses_fs1=1,
                uses_fs2=1,
            ),
        ),
        (
            "FEQ.S",
            _rv32f_expected(
                reg_write=1,
                fpu_unit_sel=0x3,
                fpu_op=0x5,
                fp_sets_flags=1,
                uses_fs1=1,
                uses_fs2=1,
            ),
        ),
        (
            "FLT.S",
            _rv32f_expected(
                reg_write=1,
                fpu_unit_sel=0x3,
                fpu_op=0x6,
                fp_sets_flags=1,
                uses_fs1=1,
                uses_fs2=1,
            ),
        ),
        (
            "FLE.S",
            _rv32f_expected(
                reg_write=1,
                fpu_unit_sel=0x3,
                fpu_op=0x7,
                fp_sets_flags=1,
                uses_fs1=1,
                uses_fs2=1,
            ),
        ),
        (
            "FCVT.W.S",
            _rv32f_expected(
                reg_write=1,
                fpu_unit_sel=0x3,
                fpu_op=0x8,
                fp_uses_rm=1,
                fp_sets_flags=1,
                uses_fs1=1,
            ),
        ),
        (
            "FCVT.WU.S",
            _rv32f_expected(
                reg_write=1,
                fpu_unit_sel=0x3,
                fpu_op=0x9,
                fp_uses_rm=1,
                fp_sets_flags=1,
                uses_fs1=1,
            ),
        ),
        (
            "FCVT.S.W",
            _rv32f_expected(
                fp_reg_write=1,
                fpu_unit_sel=0x3,
                fpu_op=0xA,
                fp_uses_rm=1,
                fp_sets_flags=1,
                uses_rs1=1,
            ),
        ),
        (
            "FCVT.S.WU",
            _rv32f_expected(
                fp_reg_write=1,
                fpu_unit_sel=0x3,
                fpu_op=0xB,
                fp_uses_rm=1,
                fp_sets_flags=1,
                uses_rs1=1,
            ),
        ),
        (
            "FMV.X.W",
            _rv32f_expected(
                reg_write=1,
                fpu_unit_sel=0x3,
                fpu_op=0xC,
                uses_fs1=1,
            ),
        ),
        (
            "FMV.W.X",
            _rv32f_expected(
                fp_reg_write=1,
                fpu_unit_sel=0x3,
                fpu_op=0xD,
                uses_rs1=1,
            ),
        ),
        (
            "FCLASS.S",
            _rv32f_expected(
                reg_write=1,
                fpu_unit_sel=0x3,
                fpu_op=0xE,
                uses_fs1=1,
            ),
        ),
    ]

    aligned_addrs = [idx * 4 for idx in range(len(specs))]
    assert len(program) == len(specs) * 2 and all(
        addr in program and (program[addr] & 0x3) == 0x3 for addr in aligned_addrs
    ), (
        f"Expected {len(specs)} 32-bit assembled instructions ({len(specs) * 2} "
        f"halfword-aligned entries), got {len(program)}"
    )

    compute_selectors = {}

    for idx, (mnemonic, expected) in enumerate(specs):
        word = program[idx * 4] & 0xFFFFFFFF
        dut.instr.value = word
        await Timer(1, unit="ns")

        for port in OUTPUT_PORTS:
            observed = int(getattr(dut, port).value)
            exp = expected[port]
            assert observed == exp, (
                f"{mnemonic} (instr=0x{word:08X}): port {port} expected "
                f"{_fmt_port_val(port, exp)}, got {_fmt_port_val(port, observed)}"
            )

        reg_write = int(dut.reg_write.value)
        fp_reg_write = int(dut.fp_reg_write.value)
        data_write = int(dut.data_write.value)
        assert reg_write + fp_reg_write + data_write == 1, (
            f"{mnemonic}: expected exactly one of reg_write/fp_reg_write/data_write "
            f"to be 1, got ({reg_write}, {fp_reg_write}, {data_write})"
        )

        unit_sel = int(dut.fpu_unit_sel.value)
        fpu_op = int(dut.fpu_op.value)
        if mnemonic not in ("FLW", "FSW"):
            key = (unit_sel, fpu_op)
            assert key not in compute_selectors, (
                f"{mnemonic} shares (fpu_unit_sel=0x{unit_sel:X}, fpu_op=0x{fpu_op:X}) "
                f"with {compute_selectors[key]}"
            )
            compute_selectors[key] = mnemonic

    assert len(compute_selectors) == 24, (
        f"Expected 24 distinct (fpu_unit_sel, fpu_op) pairs across FPU-compute "
        f"instructions, got {len(compute_selectors)}"
    )
