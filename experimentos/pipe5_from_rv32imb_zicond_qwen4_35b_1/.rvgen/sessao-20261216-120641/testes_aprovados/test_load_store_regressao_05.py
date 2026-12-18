import cocotb
from cocotb.triggers import Timer

# RV32I architectural opcode values presented on the public opcode input.
OP_LOAD  = 0x03   # load  class
OP_STORE = 0x23   # store class

# funct3 selectors for the store class.
F_SB = 0x0
F_SH = 0x1
F_SW = 0x2

# data_width encodings (CPU public-port encoding, forwarded unchanged by parent).
W_BYTE = 0x0   # byte
W_HALF = 0x1   # halfword
W_WORD = 0x2   # word


async def drive(dut, rs1=0x00000000, rs2=0x00000000, imm_i=0x00000000,
                imm_s=0x00000000, opcode=OP_LOAD, funct3=0x0,
                data_read_data=0x00000000):
    """Drive every input port to a known value; combinational outputs settle.

    load_store is purely combinational (no clk, no reset, no state), so a
    short Timer lets the outputs propagate before they are observed.
    """
    dut.rs1_data.value       = rs1
    dut.rs2_data.value       = rs2
    dut.imm_i.value          = imm_i
    dut.imm_s.value          = imm_s
    dut.opcode.value         = opcode
    dut.funct3.value         = funct3
    dut.data_read_data.value = data_read_data
    await Timer(1, unit="ns")


@cocotb.test()
async def test_sw_store_width_exact_failure(dut):
    """Exact failure evidence: SW must encode data_width = 0x2 (word).

    The original src/load_store.vhd failed to compile at the SW arm because
    the width literal did not match the declared width of data_width. This
    test pins the corrected word-store encoding so the regression cannot
    pass with a wrong-width or missing SW width. The expected value comes
    directly from the evidence and is not weakened.
    """
    await drive(dut, rs1=0x10000000, rs2=0xDEADBEEF, imm_s=0x00000004,
                opcode=OP_STORE, funct3=F_SW)
    got = int(dut.data_width.value)
    assert got == W_WORD, (
        f"SW store: expected data_width=0x2 (word), observed 0x{got:X}"
    )
    wr = int(dut.data_write.value)
    assert wr == 1, (
        f"SW store: expected data_write=1, observed {wr}"
    )


@cocotb.test()
async def test_store_widths_pairwise_distinct_no_three(dut):
    """Closely related edge cases: the full store-width set.

    SB -> 0x0 (byte), SH -> 0x1 (halfword), SW -> 0x2 (word). The three
    encodings must be pairwise-distinct and the value 0x3 must never be
    produced. Vary only funct3 within the STORE class.
    """
    widths = {}
    for name, f3 in (("SB", F_SB), ("SH", F_SH), ("SW", F_SW)):
        await drive(dut, rs1=0x20000000, rs2=0xA5A55A5A, imm_s=0x00000008,
                    opcode=OP_STORE, funct3=f3)
        widths[name] = int(dut.data_width.value)

    sb_w = widths["SB"]
    sh_w = widths["SH"]
    sw_w = widths["SW"]

    assert sb_w == W_BYTE, (
        f"SB store: expected data_width=0x0 (byte), observed 0x{sb_w:X}"
    )
    assert sh_w == W_HALF, (
        f"SH store: expected data_width=0x1 (halfword), observed 0x{sh_w:X}"
    )
    assert sw_w == W_WORD, (
        f"SW store: expected data_width=0x2 (word), observed 0x{sw_w:X}"
    )
    assert len(set(widths.values())) == 3, (
        f"store widths must be pairwise-distinct, observed {widths}"
    )
    assert all(w != 0x3 for w in widths.values()), (
        f"data_width 0x3 must never be produced, observed {widths}"
    )


@cocotb.test()
async def test_store_write_data_not_truncated(dut):
    """Closely related edge case: store write-data passthrough.

    data_write_data carries all 32 bits of rs2_data untruncated for SB, SH
    and SW alike. The unit does not zero or truncate high bits; memory
    selects the low 8/16/32 bits according to data_width. Vary only rs2_data.
    """
    patterns = (0x00000000, 0xFFFFFFFF, 0xA5A55A5A, 0xDEADBEEF)
    for f3 in (F_SB, F_SH, F_SW):
        for pat in patterns:
            await drive(dut, rs1=0x10000000, rs2=pat, imm_s=0x00000004,
                        opcode=OP_STORE, funct3=f3)
            got = int(dut.data_write_data.value)
            assert got == pat, (
                f"store funct3=0x{f3:X} rs2=0x{pat:08X}: "
                f"expected data_write_data=0x{pat:08X}, observed 0x{got:08X}"
            )
            wr = int(dut.data_write.value)
            assert wr == 1, (
                f"store funct3=0x{f3:X}: expected data_write=1, observed {wr}"
            )


@cocotb.test()
async def test_sw_width_stable_across_operands(dut):
    """Closely related edge case: SW width is unconditional.

    data_width for SW must remain 0x2 (word) for any rs1_data, imm_s,
    rs2_data, or data_read_data. Only funct3 selects the width, so varying
    the operands must not change the encoding. This guards against a fix
    that makes the word-store width depend on unrelated inputs.
    """
    operand_sets = (
        (0x00000000, 0x00000000, 0x00000000, 0x00000000),
        (0xFFFFFFFF, 0xFFFFFFFF, 0xFFFFFFFF, 0xFFFFFFFF),
        (0x80000000, 0x00000002, 0xA5A55A5A, 0x12345678),
        (0x00000003, 0x00000003, 0x00000000, 0x00000000),
    )
    for rs1, imm_s, rs2, rdd in operand_sets:
        await drive(dut, rs1=rs1, rs2=rs2, imm_s=imm_s,
                    opcode=OP_STORE, funct3=F_SW, data_read_data=rdd)
        got = int(dut.data_width.value)
        assert got == W_WORD, (
            f"SW store rs1=0x{rs1:08X} imm_s=0x{imm_s:08X} rs2=0x{rs2:08X}: "
            f"expected data_width=0x2 (word), observed 0x{got:X}"
        )
