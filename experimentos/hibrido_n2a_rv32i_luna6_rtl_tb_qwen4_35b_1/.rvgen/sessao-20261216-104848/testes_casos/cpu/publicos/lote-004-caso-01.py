import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32i


@cocotb.test()
async def test_sb_x0_base_effective_address(dut):
    """SB with x0 as base: data_addr reflects the nonzero S-immediate byte address.

    Ports exercised (all declared by entity `cpu`):
      inputs  : clk, rst, instr_data, data_read_data
      outputs : data_addr
    """
    # Drive every input port to a known value.
    dut.clk.value = 0
    dut.rst.value = 1
    dut.data_read_data.value = 0x00000000

    # Legal program: SB using x0 as base with a nonzero S-immediate whose
    # low address bits are nonzero, followed by a halt loop.
    program = assemble_rv32i("""
sb x1, 5(x0)
halt: jal x0, halt
""")

    # rst is asynchronous and active high: let it propagate without a clock edge.
    await Timer(1, unit="ns")

    # Deassert reset. PC remains 0x00000000; execution resumes at the next edge.
    dut.rst.value = 0
    await Timer(1, unit="ns")

    # Provide the instruction word at the current PC (0x00000000).
    dut.instr_data.value = program[0]
    await Timer(1, unit="ns")

    # Observe the store effective byte address. The base is x0 (0x00000000)
    # and the S-immediate is 5, so data_addr must be 0x00000005 with its
    # low address bits preserved.
    observed_addr = int(dut.data_addr.value)
    expected_addr = 0x00000005
    assert observed_addr == expected_addr, (
        f"expected data_addr 0x{expected_addr:08x}, observed 0x{observed_addr:08x}"
    )
