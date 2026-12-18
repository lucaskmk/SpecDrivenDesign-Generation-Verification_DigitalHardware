import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32imb_zicond


def _expected_bit_delta(k: int) -> tuple[int, int, int, int, int]:
    if 0 <= k <= 6:
        return (0x00000000, 0x00000000, 0x00000000, 0x00000000, 0x00000000)
    if k == 7:
        return (0x00000000, 0x00000001, 0x00000800, 0x00000000, 0x00000000)
    if 8 <= k <= 11:
        bit = 1 << (k - 7)
        return (0x00000000, bit, bit, 0x00000000, 0x00000000)
    if 12 <= k <= 19:
        bit = 1 << k
        return (0x00000000, 0x00000000, 0x00000000, bit, bit)
    if k == 20:
        return (0x00000001, 0x00000000, 0x00000000, 0x00100000, 0x00000800)
    if 21 <= k <= 24:
        return (1 << (k - 20), 0x00000000, 0x00000000, 1 << k, 1 << (k - 20))
    if 25 <= k <= 30:
        low_bit = 1 << (k - 20)
        return (low_bit, low_bit, low_bit, 1 << k, low_bit)
    if k == 31:
        return (0xFFFFF800, 0xFFFFF800, 0xFFFFF000, 0x80000000, 0xFFF00000)
    raise ValueError(f"Bit index out of range: {k}")


def _check_outputs(
    dut,
    label: str,
    instr_val: int,
    expected: tuple[int, int, int, int, int],
) -> None:
    ports = (
        ("imm_i", dut.imm_i),
        ("imm_s", dut.imm_s),
        ("imm_b", dut.imm_b),
        ("imm_u", dut.imm_u),
        ("imm_j", dut.imm_j),
    )
    for (name, port), exp in zip(ports, expected):
        obs = int(port.value)
        assert obs == exp, (
            f"{label} (instr=0x{instr_val:08X}) {name} mismatch: "
            f"expected 0x{exp:08X}, got 0x{obs:08X}"
        )
    assert (int(dut.imm_b.value) & 0x00000001) == 0x00000000, (
        f"{label}: imm_b(0) must remain 0"
    )
    assert (int(dut.imm_j.value) & 0x00000001) == 0x00000000, (
        f"{label}: imm_j(0) must remain 0"
    )
    assert (int(dut.imm_u.value) & 0x00000FFF) == 0x00000000, (
        f"{label}: imm_u(11 downto 0) must remain 0x000"
    )


@cocotb.test()
async def test_imm_gen_single_bit_localization(dut):
    zero_baseline = (0x00000000, 0x00000000, 0x00000000, 0x00000000, 0x00000000)
    ones_baseline = (0xFFFFFFFF, 0xFFFFFFFF, 0xFFFFFFFE, 0xFFFFF000, 0xFFFFFFFE)

    program = assemble_rv32imb_zicond(
        """
        lb x0, 0(x0)
        addi x0, x0, 0
        auipc x0, 0
        lui x0, 0
        add x0, x0, x0
        sb x0, 0(x0)
        b_zero: beq x0, x0, b_zero
        j_zero: jal x0, j_zero
        lui x1, 0
        lui x2, 0
        lui x4, 0
        lui x8, 0
        lui x16, 0
        lui x0, 1
        lui x0, 2
        lui x0, 4
        lui x0, 8
        lui x0, 16
        lui x0, 32
        lui x0, 64
        lui x0, 128
        lui x0, 256
        lui x0, 512
        lui x0, 1024
        lui x0, 2048
        lui x0, 4096
        lui x0, 8192
        lui x0, 16384
        lui x0, 32768
        lui x0, 65536
        lui x0, 131072
        lui x0, 262144
        lui x0, 524288
        andi x31, x31, -1
        auipc x31, 1048575
        lui x31, 1048575
        lui x30, 1048575
        lui x29, 1048575
        lui x27, 1048575
        lui x23, 1048575
        lui x15, 1048575
        lui x31, 1048574
        lui x31, 1048573
        lui x31, 1048571
        lui x31, 1048567
        lui x31, 1048559
        lui x31, 1048543
        lui x31, 1048511
        lui x31, 1048447
        lui x31, 1048319
        lui x31, 1048063
        lui x31, 1047551
        lui x31, 1046527
        lui x31, 1044479
        lui x31, 1040383
        lui x31, 1032191
        lui x31, 1015807
        lui x31, 983039
        lui x31, 917503
        lui x31, 786431
        lui x31, 524287
        """
    )
    pcs = sorted(program)

    dut.instr.value = 0x00000000
    await Timer(1, unit="ns")
    _check_outputs(dut, "all-zero baseline", 0x00000000, zero_baseline)

    zero_opcode_labels = (
        "opcode zero-fields lb",
        "opcode zero-fields addi",
        "opcode zero-fields auipc",
        "opcode zero-fields lui",
        "opcode zero-fields add",
        "opcode zero-fields sb",
        "opcode zero-fields beq",
        "opcode zero-fields jal",
    )
    idx = 0
    for label in zero_opcode_labels:
        instr_val = program[pcs[idx]]
        idx += 1
        dut.instr.value = instr_val
        await Timer(1, unit="ns")
        _check_outputs(dut, label, instr_val, zero_baseline)

    for k in range(7, 32):
        instr_val = program[pcs[idx]]
        idx += 1
        dut.instr.value = instr_val
        await Timer(1, unit="ns")
        _check_outputs(dut, f"walking-1 bit {k}", instr_val, _expected_bit_delta(k))

    ones_opcode_labels = (
        "opcode ones-fields andi",
        "opcode ones-fields auipc",
        "opcode ones-fields lui",
    )
    for label in ones_opcode_labels:
        instr_val = program[pcs[idx]]
        idx += 1
        dut.instr.value = instr_val
        await Timer(1, unit="ns")
        _check_outputs(dut, label, instr_val, ones_baseline)

    for k in range(7, 32):
        instr_val = program[pcs[idx]]
        idx += 1
        delta = _expected_bit_delta(k)
        expected = tuple(base ^ d for base, d in zip(ones_baseline, delta))
        dut.instr.value = instr_val
        await Timer(1, unit="ns")
        _check_outputs(dut, f"walking-0 bit {k}", instr_val, expected)
