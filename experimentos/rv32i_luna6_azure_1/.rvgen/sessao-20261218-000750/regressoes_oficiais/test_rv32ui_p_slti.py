import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer
from rvgen.riscv_asm import assemble_rv32i


@cocotb.test()
async def test_slti_signed_comparison_minimum_signed_value(dut):
    program = assemble_rv32i(
        """
        lui x1, 0x80000
        slti x2, x1, 0
        sw x2, 0(x0)
    halt: jal x0, halt
        """
    )

    dut.instr_data.value = 0x00000000
    dut.data_read_data.value = 0x00000000
    dut.rst.value = 1

    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    await Timer(1, unit="ns")
    assert int(dut.instr_addr.value) == 0x00000000, (
        f"reset PC expected 0x00000000, observed 0x{int(dut.instr_addr.value):08X}"
    )
    assert int(dut.data_write.value) == 0, (
        f"data_write during reset expected 0, observed {int(dut.data_write.value)}"
    )

    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    dut.rst.value = 0

    expected_pcs = (0x00000000, 0x00000004, 0x00000008)
    data_words = {}

    for expected_pc in expected_pcs:
        pc = int(dut.instr_addr.value)
        assert pc == expected_pc, (
            f"instruction PC expected 0x{expected_pc:08X}, observed 0x{pc:08X}"
        )

        dut.instr_data.value = program[pc]
        await Timer(1, unit="ns")

        if expected_pc == 0x00000008:
            assert int(dut.data_write.value) == 1, (
                f"final store expected data_write=1, observed {int(dut.data_write.value)}"
            )
            assert int(dut.data_addr.value) == 0x00000000, (
                f"store address expected 0x00000000, observed 0x{int(dut.data_addr.value):08X}"
            )
            assert int(dut.data_width.value) == 0x2, (
                f"store width expected 0x2, observed 0x{int(dut.data_width.value):X}"
            )
            store_value = int(dut.data_write_data.value)
            assert store_value == 0x00000001, (
                f"SLTI result stored expected 0x00000001, observed 0x{store_value:08X}"
            )
        else:
            assert int(dut.data_write.value) == 0, (
                f"non-store at PC 0x{expected_pc:08X} expected data_write=0, "
                f"observed {int(dut.data_write.value)}"
            )

        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")

        if expected_pc == 0x00000008:
            data_words[0x00000000] = store_value

    observed_word = data_words.get(0x00000000, 0xFFFFFFFF)
    assert observed_word == 0x00000001, (
        f"committed word expected 0x00000001, observed 0x{observed_word:08X}"
    )
