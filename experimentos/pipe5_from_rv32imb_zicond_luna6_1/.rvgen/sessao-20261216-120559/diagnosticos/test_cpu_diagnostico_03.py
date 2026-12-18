import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer


@cocotb.test()
async def test_cpu_diagnostico_03(dut):
    def addi(rd, rs1, imm):
        return ((imm & 0xFFF) << 20) | (rs1 << 15) | (rd << 7) | 0x13

    def sw(rs2, rs1, imm):
        imm &= 0xFFF
        return (
            ((imm >> 5) << 25)
            | (rs2 << 20)
            | (rs1 << 15)
            | (0x2 << 12)
            | ((imm & 0x1F) << 7)
            | 0x23
        )

    program = {
        0x00: addi(1, 0, 0x40),
        0x04: addi(2, 0, 0x5A),
        0x08: sw(2, 1, 4),
        0x0C: 0x0000006F,  # jal x0, 0
    }

    dut.clk.value = 0
    dut.rst.value = 1
    dut.instr_data.value = 0x00000013
    dut.data_read_data.value = 0x00000000

    clock = Clock(dut.clk, 10, unit="ns")
    clock.start()
    await Timer(2, unit="ns")

    dut.instr_data.value = program[0x00]
    dut.rst.value = 0

    expected = (1, 0x44, 0x2, 0x0000005A)
    observed = None

    for _ in range(12):
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")

        pc = int(dut.instr_addr.value)
        dut.instr_data.value = program.get(pc, 0x00000013)

        if int(dut.data_write.value):
            observed = (
                int(dut.data_write.value),
                int(dut.data_addr.value),
                int(dut.data_width.value),
                int(dut.data_write_data.value),
            )

    assert observed == expected, (
        f"expected store (write, addr, width, data) "
        f"(0x1, 0x00000044, 0x2, 0x0000005A), observed {observed}"
    )
