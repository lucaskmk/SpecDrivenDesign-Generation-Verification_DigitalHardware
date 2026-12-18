import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer


@cocotb.test()
async def test_rs1_reads_stored_word(dut):
    register = 0x0D
    word = 0xA5C37E91

    dut.clk.value = 0
    dut.rst.value = 1
    dut.rs1_addr.value = 0x00
    dut.rs2_addr.value = register
    dut.rd_addr.value = register
    dut.rd_write.value = 0
    dut.rd_data.value = word

    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start(start_high=False))
    await Timer(1, unit="ns")
    dut.rst.value = 0
    dut.rd_write.value = 1

    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    dut.rd_write.value = 0

    observed = int(dut.rs2_data.value)
    assert observed == word, (
        f"Support read: expected 0x{word:08X}, observed 0x{observed:08X}"
    )

    dut.rs1_addr.value = register
    await Timer(1, unit="ns")
    observed = int(dut.rs1_data.value)
    assert observed == word, (
        f"First read port: expected 0x{word:08X}, observed 0x{observed:08X}"
    )
