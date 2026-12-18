import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer
from rvgen.riscv_asm import assemble_rv32imb_zicond


@cocotb.test()
async def test_normal_capture_with_valid_low(dut):
    instr_word = assemble_rv32imb_zicond("addi x1, x0, 7")[0]

    dut.clk.value = 0
    dut.rst.value = 1
    dut.hold.value = 0
    dut.bubble.value = 0
    dut.pc_in.value = 0x13579BDF
    dut.instr_in.value = instr_word
    dut.rs1_data_in.value = 0x2468ACE1
    dut.rs2_data_in.value = 0x5A3C7E91
    dut.valid_in.value = 0

    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    await Timer(1, unit="ns")
    dut.rst.value = 0

    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    assert int(dut.pc_out.value) == 0x13579BDF, (
        f"expected pc_out=0x13579BDF, observed 0x{int(dut.pc_out.value):08X}"
    )
    assert int(dut.instr_out.value) == instr_word, (
        f"expected instr_out=0x{instr_word:08X}, observed 0x{int(dut.instr_out.value):08X}"
    )
    assert int(dut.rs1_data_out.value) == 0x2468ACE1, (
        f"expected rs1_data_out=0x2468ACE1, observed 0x{int(dut.rs1_data_out.value):08X}"
    )
    assert int(dut.rs2_data_out.value) == 0x5A3C7E91, (
        f"expected rs2_data_out=0x5A3C7E91, observed 0x{int(dut.rs2_data_out.value):08X}"
    )
    assert int(dut.valid_out.value) == 0, (
        f"expected valid_out=0x0, observed 0x{int(dut.valid_out.value):X}"
    )
