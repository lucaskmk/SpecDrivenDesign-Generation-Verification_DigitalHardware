import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge, Timer


def assemble_rv32i(source: str) -> int:
    """Assemble the ADDI instruction used by this test."""
    mnemonic, operands = source.strip().split(None, 1)
    if mnemonic.lower() != "addi":
        raise ValueError(f"unsupported instruction: {mnemonic}")

    rd_text, rs1_text, imm_text = (part.strip() for part in operands.split(","))
    rd = int(rd_text.lower().removeprefix("x"))
    rs1 = int(rs1_text.lower().removeprefix("x"))
    imm = int(imm_text, 0)

    if not 0 <= rd < 32 or not 0 <= rs1 < 32:
        raise ValueError("register index must be in the range x0 through x31")
    if not -2048 <= imm <= 2047:
        raise ValueError("ADDI immediate must fit in 12 signed bits")

    return ((imm & 0xFFF) << 20) | (rs1 << 15) | (rd << 7) | 0x13


@cocotb.test()
async def asynchronous_reset_clears_nonzero_pc_during_low_phase(dut):
    dut.clk.value = 0
    dut.rst.value = 1
    dut.instr_data.value = assemble_rv32i("addi x1, x0, 1")
    dut.data_read_data.value = 0x00000000

    clock = Clock(dut.clk, 10, unit="ns")
    cocotb.start_soon(clock.start(start_high=False))

    await Timer(1, unit="ns")
    dut.rst.value = 0

    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    await FallingEdge(dut.clk)
    await Timer(1, unit="ns")
    assert int(dut.clk.value) == 0, "expected clock low before reset assertion"
    pc_before_reset = int(dut.instr_addr.value)
    assert pc_before_reset != 0x00000000, (
        f"expected nonzero instr_addr before reset, observed 0x{pc_before_reset:08X}"
    )

    dut.rst.value = 1
    await Timer(1, unit="ns")

    assert int(dut.clk.value) == 0, "expected no clock edge during reset assertion"
    pc_after_reset = int(dut.instr_addr.value)
    assert pc_after_reset == 0x00000000, (
        f"expected instr_addr 0x00000000 immediately after reset assertion, "
        f"observed 0x{pc_after_reset:08X}"
    )
