import cocotb
from cocotb.triggers import Timer

from rvgen.riscv_asm import assemble_rv32i


@cocotb.test()
async def test_addi_non_store_deasserts_data_write(dut):
    """Non-store data_write deassertion: a legal ADDI at the current PC
    must leave data_write low.

    Ports exercised (all declared by entity `cpu`):
      inputs  : clk, rst, instr_data, data_read_data
      outputs : data_write, instr_addr
    """
    # Legal RV32I source: ADDI at address 0x00000000, followed by the
    # standard halt loop so the program is complete and legal.
    program = assemble_rv32i(
        "addi x1, x0, 5\n"
        "halt: jal x0, halt"
    )

    # Drive every input port to a known value and assert asynchronous reset.
    dut.clk.value = 0
    dut.rst.value = 1
    dut.instr_data.value = 0x00000000
    dut.data_read_data.value = 0x00000000
    await Timer(1, unit="ns")

    # Support/witness path: reset-to-zero establishes the starting PC.
    pc_start = int(dut.instr_addr.value)
    assert pc_start == 0x00000000, (
        f"expected instr_addr 0x00000000 after reset, observed 0x{pc_start:08x}"
    )

    # Leave reset without any clock edge so the ADDI at 0x00000000 remains
    # the current instruction, then present it through the fetch port.
    dut.rst.value = 0
    dut.instr_data.value = program[pc_start]  # legal ADDI x1, x0, 5
    dut.data_read_data.value = 0x00000000
    await Timer(1, unit="ns")

    # Public observation: a non-store instruction deasserts data_write.
    observed_write = int(dut.data_write.value)
    assert observed_write == 0, (
        f"expected data_write 0 for non-store ADDI at 0x{pc_start:08x}, "
        f"observed {observed_write}"
    )

    # Leave the DUT in a known state.
    dut.clk.value = 0
    dut.rst.value = 1
    await Timer(1, unit="ns")
