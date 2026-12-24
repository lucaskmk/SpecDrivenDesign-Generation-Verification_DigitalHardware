import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge, Timer

from rvgen.riscv_asm import assemble_rv32imfcb_zicond_zicsr


@cocotb.test()
async def redirect_loads_target_and_inserts_bubble(dut):
    """With stall low, a redirect loads the target into PC and bubbles IF/ID."""
    captured_word = assemble_rv32imfcb_zicond_zicsr("addi x1, x0, 5")[0]
    redirect_word = assemble_rv32imfcb_zicond_zicsr("addi x2, x0, 9")[0]
    target = 0x00000120

    dut.rst.value = 1
    dut.stall.value = 0
    dut.redirect.value = 0
    dut.redirect_pc.value = 0x00000000
    dut.instr_data.value = captured_word
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    # Release reset away from the rising edge.
    await FallingEdge(dut.clk)
    dut.rst.value = 0

    # Support: one normal advance produces a valid IF/ID entry.
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    pc_before = int(dut.instr_addr.value)
    valid_before = int(dut.id_valid.value)
    assert valid_before == 1, (
        f"support advance: expected id_valid=1, observed {valid_before}"
    )
    assert pc_before == 0x00000004, (
        f"support advance: expected instr_addr=0x00000004, "
        f"observed 0x{pc_before:08X}"
    )

    # Redirect with stall deasserted.
    await FallingEdge(dut.clk)
    dut.redirect.value = 1
    dut.redirect_pc.value = target
    dut.instr_data.value = redirect_word

    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    pc_after = int(dut.instr_addr.value)
    valid_after = int(dut.id_valid.value)
    assert pc_after == target, (
        f"redirect: expected instr_addr=0x{target:08X}, "
        f"observed 0x{pc_after:08X}"
    )
    assert valid_after == 0, (
        f"redirect: expected id_valid=0 (bubble), observed {valid_after}"
    )
