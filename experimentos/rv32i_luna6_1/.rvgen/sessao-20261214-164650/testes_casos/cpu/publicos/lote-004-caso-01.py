import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer
from rvgen.riscv_asm import assemble_rv32i


@cocotb.test()
async def test_jal_x0_zero_offset_preserves_fetch_address(dut):
    program = assemble_rv32i("halt: jal x0, halt")

    dut.rst.value = 1
    dut.instr_data.value = 0x00000000
    dut.data_read_data.value = 0x00000000
    clock = Clock(dut.clk, 10, unit="ns")
    clock.start()

    await Timer(1, unit="ns")
    observed = int(dut.instr_addr.value)
    assert observed == 0x00000000, (
        f"expected instr_addr=0x00000000 during reset, observed 0x{observed:08X}"
    )

    dut.instr_data.value = program[0x00000000]
    await Timer(1, unit="ns")
    dut.rst.value = 0
    await Timer(1, unit="ns")

    observed = int(dut.instr_addr.value)
    assert observed == 0x00000000, (
        f"expected instr_addr=0x00000000 before JAL execution, observed 0x{observed:08X}"
    )

    for execution in range(3):
        fetch_addr = int(dut.instr_addr.value)
        assert fetch_addr == 0x00000000, (
            f"expected halt address 0x00000000 before execution {execution + 1}, "
            f"observed 0x{fetch_addr:08X}"
        )
        dut.instr_data.value = program[fetch_addr]
        await Timer(1, unit="ns")

        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")

        observed = int(dut.instr_addr.value)
        assert observed == 0x00000000, (
            f"expected instr_addr=0x00000000 after execution {execution + 1}, "
            f"observed 0x{observed:08X}"
        )
