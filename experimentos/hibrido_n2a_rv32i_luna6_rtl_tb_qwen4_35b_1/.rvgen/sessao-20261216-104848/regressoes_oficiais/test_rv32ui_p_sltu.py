import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32i


@cocotb.test()
async def test_sltu_unsigned_three_seven_stored(dut):
    """Reproduce the architectural case rejected by official rv32ui-p-sltu (case 4):
    `sltu` with rs1=0x00000003 and rs2=0x00000007 must produce 1 in the destination
    register. The result is observed through the official witness path: storing the
    destination register to data memory.

    Ports exercised (all declared by entity `cpu`):
      inputs  : clk, rst, instr_data, data_read_data
      outputs : instr_addr, data_addr, data_write, data_width, data_write_data
    """
    # Smallest legal RV32I scenario: load the two operands, compute sltu, store the
    # result, then park in the halt loop. Branch/jump targets are labels only.
    program = assemble_rv32i(
        "addi x1, x0, 3\n"
        "addi x2, x0, 7\n"
        "sltu x3, x1, x2\n"
        "sw x3, 0(x0)\n"
        "halt: jal x0, halt\n"
    )

    # Drive every input port to a known value.
    dut.clk.value = 0
    dut.rst.value = 1
    dut.instr_data.value = 0x00000000
    dut.data_read_data.value = 0x00000000

    # rst is asynchronous and active high: assert it without any clock edge.
    await Timer(1, unit="ns")
    observed = int(dut.instr_addr.value)
    assert observed == 0x00000000, (
        f"expected instr_addr 0x00000000 while rst=1, observed 0x{observed:08x}"
    )

    # Deassert reset without a clock edge; PC must stay at 0x00000000.
    dut.rst.value = 0
    await Timer(1, unit="ns")
    observed = int(dut.instr_addr.value)
    assert observed == 0x00000000, (
        f"expected instr_addr 0x00000000 after reset deassert, observed 0x{observed:08x}"
    )

    # Present the first instruction at PC 0x00000000 and let combinational logic settle.
    dut.instr_data.value = program[0x00000000]
    await Timer(1, unit="ns")

    # Execute the three setup instructions (addi, addi, sltu), one per rising edge.
    # After each edge, fetch the instruction for the new PC.
    for _ in range(3):
        dut.clk.value = 1
        await Timer(1, unit="ns")
        dut.clk.value = 0
        await Timer(1, unit="ns")
        pc = int(dut.instr_addr.value)
        dut.instr_data.value = program[pc]
        await Timer(1, unit="ns")

    # PC is now 0x0000000C and the current instruction is `sw x3, 0(x0)`.
    # The store transaction is combinational and must be valid before its rising edge.
    observed = int(dut.instr_addr.value)
    assert observed == 0x0000000C, (
        f"expected store at PC 0x0000000c, observed 0x{observed:08x}"
    )
    observed = int(dut.data_write.value)
    assert observed == 1, (
        f"expected data_write=1 for sw, observed {observed}"
    )
    observed = int(dut.data_addr.value)
    assert observed == 0x00000000, (
        f"expected data_addr 0x00000000, observed 0x{observed:08x}"
    )
    observed = int(dut.data_width.value)
    assert observed == 0x2, (
        f"expected data_width 0x2 (word) for sw, observed 0x{observed:02x}"
    )
    # The stored word is x3, the sltu destination: unsigned 3 < 7 is true, so x3 == 1.
    observed = int(dut.data_write_data.value)
    assert observed == 0x00000001, (
        f"expected data_write_data 0x00000001 (sltu 3<7), observed 0x{observed:08x}"
    )

    # Rising edge commits the store to the external memory and advances PC to halt.
    dut.clk.value = 1
    await Timer(1, unit="ns")
    dut.clk.value = 0
    await Timer(1, unit="ns")

    # The program must now be parked in the halt loop at PC 0x00000010.
    pc = int(dut.instr_addr.value)
    assert pc == 0x00000010, (
        f"expected halt PC 0x00000010 after the store, observed 0x{pc:08x}"
    )
    dut.instr_data.value = program[pc]
    await Timer(1, unit="ns")
