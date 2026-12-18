import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_pc_plus4(dut):
    # Drive every input to a known value.
    dut.pc.value = 0x00001000
    dut.imm_i.value = 0x00000000
    dut.imm_b.value = 0x00000000
    dut.imm_j.value = 0x00000000
    dut.rs1_data.value = 0x00000000
    dut.pc_src.value = 0b00

    # Allow the combinational logic to settle.
    await Timer(1, unit="ns")

    # pc_plus4 is always pc + 4, independent of pc_src and immediates.
    assert int(dut.pc_plus4.value) == 0x00001004, (
        f"expected pc_plus4 = 0x00001004, observed 0x{int(dut.pc_plus4.value):08X}"
    )
