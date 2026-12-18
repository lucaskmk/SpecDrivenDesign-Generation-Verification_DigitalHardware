import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32i


@cocotb.test()
async def test_sb_asserts_data_write(dut):
    """Store classification: a legal SB instruction asserts data_write.

    Ports exercised (all declared by entity `cpu`):
      inputs  : clk, rst, instr_data, data_read_data
      outputs : data_write
    """
    # Drive every input port to a known value.
    dut.clk.value = 0
    dut.rst.value = 1
    dut.data_read_data.value = 0x00000000

    # rst is asynchronous and active high: let simulation time propagate it
    # without applying any clock edge.
    await Timer(1, unit="ns")

    # After reset, the current PC is 0x00000000. Present a legal SB instruction
    # using x0 for its base and store-data registers.
    program = assemble_rv32i("sb x0, 0(x0)")
    dut.instr_data.value = program[0x00000000]

    # Let combinational logic propagate; no clock edge is needed to observe
    # this combinational behavior.
    await Timer(1, unit="ns")

    observed = int(dut.data_write.value)
    assert observed == 1, (
        f"expected data_write 1 for SB instruction, observed {observed}"
    )
