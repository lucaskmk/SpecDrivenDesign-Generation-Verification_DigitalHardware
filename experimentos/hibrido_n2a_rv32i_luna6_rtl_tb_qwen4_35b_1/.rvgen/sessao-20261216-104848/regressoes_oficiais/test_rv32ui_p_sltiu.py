import cocotb
from cocotb.triggers import Timer, RisingEdge
from rvgen.riscv_asm import assemble_rv32i


@cocotb.test()
async def test_sltiu_rs1_one_imm_one(dut):
    """SLTIU with rs1=0x00000001 and immediate=0x001 must produce 0x00000000.

    Reproduces the architectural case rejected by official rv32ui-p-sltiu
    (TEST_IMM_OP 3: sltiu rd, rs1=1, imm=1 -> rd=0).  The result is observed
    through a single SW transaction on the public data ports.
    """
    # ------------------------------------------------------------------
    # Assemble the minimal legal RV32I program.
    # ------------------------------------------------------------------
    program = assemble_rv32i("""
addi x1, x0, 1
sltiu x2, x1, 1
sw x2, 0(x0)
halt: jal x0, halt
""")

    # ------------------------------------------------------------------
    # Helper: generate one clean rising edge on clk.
    # ------------------------------------------------------------------
    async def rising_edge():
        dut.clk.value = 0
        await Timer(1, unit="ns")
        dut.clk.value = 1
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")

    # ------------------------------------------------------------------
    # Initialize all public inputs and assert asynchronous reset.
    # ------------------------------------------------------------------
    dut.clk.value = 0
    dut.rst.value = 1
    dut.instr_data.value = 0x00000000
    dut.data_read_data.value = 0x00000000
    await Timer(10, unit="ns")          # hold reset well past any edge

    # Deassert reset; PC must already read 0x00000000 asynchronously.
    dut.rst.value = 0
    await Timer(1, unit="ns")
    assert int(dut.instr_addr.value) == 0x00000000, (
        f"expected instr_addr 0x00000000 after reset deassert, "
        f"observed 0x{int(dut.instr_addr.value):08x}"
    )

    # ------------------------------------------------------------------
    # Execute instruction at PC=0: addi x1, x0, 1  ->  x1 = 0x00000001
    # ------------------------------------------------------------------
    dut.instr_data.value = program[0x00000000]
    await Timer(1, unit="ns")
    await rising_edge()
    assert int(dut.instr_addr.value) == 0x00000004, (
        f"expected PC 0x00000004 after first instruction, "
        f"observed 0x{int(dut.instr_addr.value):08x}"
    )

    # ------------------------------------------------------------------
    # Execute instruction at PC=4: sltiu x2, x1, 1  ->  x2 = 0x00000000
    # (unsigned 1 < 1 is false)
    # ------------------------------------------------------------------
    dut.instr_data.value = program[0x00000004]
    await Timer(1, unit="ns")
    await rising_edge()
    assert int(dut.instr_addr.value) == 0x00000008, (
        f"expected PC 0x00000008 after sltiu, "
        f"observed 0x{int(dut.instr_addr.value):08x}"
    )

    # ------------------------------------------------------------------
    # Present the store instruction at PC=8 and verify its combinational
    # transaction outputs BEFORE the rising edge that samples the write.
    # ------------------------------------------------------------------
    dut.instr_data.value = program[0x00000008]
    await Timer(1, unit="ns")

    assert int(dut.data_write.value) == 1, (
        f"expected data_write=1 for SW, observed {int(dut.data_write.value)}"
    )
    assert int(dut.data_addr.value) == 0x00000000, (
        f"expected data_addr 0x00000000 (x0+0), "
        f"observed 0x{int(dut.data_addr.value):08x}"
    )
    assert int(dut.data_width.value) == 0x2, (
        f"expected data_width 0x2 (word), observed 0x{int(dut.data_width.value):x}"
    )
    # The focal architectural result: sltiu(1,1) = 0, stored unshifted.
    assert int(dut.data_write_data.value) == 0x00000000, (
        f"expected data_write_data 0x00000000 (sltiu result), "
        f"observed 0x{int(dut.data_write_data.value):08x}"
    )

    # ------------------------------------------------------------------
    # Rising edge samples the store; PC advances to the halt loop.
    # ------------------------------------------------------------------
    await rising_edge()
    assert int(dut.instr_addr.value) == 0x0000000c, (
        f"expected PC 0x0000000c after store, "
        f"observed 0x{int(dut.instr_addr.value):08x}"
    )

    # ------------------------------------------------------------------
    # Halt loop: jal x0, halt must keep PC at 0x0000000c and never assert
    # data_write.
    # ------------------------------------------------------------------
    dut.instr_data.value = program[0x0000000c]
    await Timer(1, unit="ns")
    for _ in range(4):
        await rising_edge()
        assert int(dut.instr_addr.value) == 0x0000000c, (
            f"halt loop must stay at 0x0000000c, "
            f"observed 0x{int(dut.instr_addr.value):08x}"
        )
        assert int(dut.data_write.value) == 0, (
            f"halt (JAL) must not assert data_write, "
            f"observed {int(dut.data_write.value)}"
        )
