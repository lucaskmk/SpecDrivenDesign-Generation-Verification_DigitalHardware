import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_ex_mem_index_mismatch_uses_supplied_data(dut):
    # Initialize every input; all operands except EX operand 1 are unused.
    for stage in ("id", "ex"):
        for index in range(1, 4):
            getattr(dut, f"{stage}_index{index}").value = 0x03
            getattr(dut, f"{stage}_kind{index}").value = 0x0
            getattr(dut, f"{stage}_data{index}").value = 0xDEADBEEF

    dut.ex_index1.value = 0x05
    dut.ex_kind1.value = 0x1
    dut.ex_data1.value = 0x11223344

    dut.ex_mem_valid.value = 1
    dut.ex_mem_mem_read.value = 0
    dut.ex_mem_kind.value = 0x1
    dut.ex_mem_rd.value = 0x05
    dut.ex_mem_value.value = 0xA5B6C7D8

    dut.mem_wb_valid.value = 0
    dut.mem_wb_kind.value = 0x1
    dut.mem_wb_rd.value = 0x05
    dut.mem_wb_value.value = 0x87654321

    async def check_outputs(expected_ex1):
        await Timer(1, unit="ns")
        for stage in ("id", "ex"):
            for index in range(1, 4):
                expected = expected_ex1 if (stage, index) == ("ex", 1) else 0x00000000
                observed = int(getattr(dut, f"{stage}_operand{index}").value)
                assert observed == expected, (
                    f"{stage}_operand{index}: expected 0x{expected:08X}, "
                    f"observed 0x{observed:08X}"
                )

    # A matching eligible producer forwards.
    await check_outputs(0xA5B6C7D8)

    # Invalidating the matching producer restores the supplied operand.
    dut.ex_mem_valid.value = 0
    await check_outputs(0x11223344)

    # An eligible producer with a different index must not forward.
    dut.ex_mem_rd.value = 0x06
    dut.ex_mem_valid.value = 1
    await check_outputs(0x11223344)
