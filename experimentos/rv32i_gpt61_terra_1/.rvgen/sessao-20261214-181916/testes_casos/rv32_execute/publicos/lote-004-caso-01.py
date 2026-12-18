import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32i


@cocotb.test()
async def test_addi_reset_override(dut):
    pc = 0x00000004
    rs1 = 0x12345678
    rs2 = 0xA5B6C7D8
    immediate = -17

    # The first instruction places the tested instruction at the supplied PC.
    program = assemble_rv32i("""
        addi x1, x2, -17
        addi x1, x2, -17
    """)

    dut.rst.value = 0
    dut.pc.value = pc
    dut.instr.value = program[pc]
    dut.rs1_data.value = rs1
    dut.rs2_data.value = rs2
    dut.data_read_data.value = 0xCAFEBABE

    outputs = {
        "next_pc": (dut.next_pc, 8),
        "rd_write": (dut.rd_write, None),
        "rd_data": (dut.rd_data, 8),
        "data_addr": (dut.data_addr, 8),
        "data_write": (dut.data_write, None),
        "data_width": (dut.data_width, 1),
        "data_write_data": (dut.data_write_data, 8),
    }

    def expected_outputs(reset):
        return {
            "next_pc": (pc + 4) & 0xFFFFFFFF,
            "rd_write": 0 if reset else 1,
            "rd_data": 0x00000000 if reset else (rs1 + immediate) & 0xFFFFFFFF,
            "data_addr": 0x00000000,
            "data_write": 0,
            "data_width": 0x2,
            "data_write_data": rs2,
        }

    for reset in (0, 1, 0):
        dut.rst.value = reset
        await Timer(1, unit="ns")
        expected = expected_outputs(reset)
        for name, (signal, digits) in outputs.items():
            observed = int(signal.value)
            value = expected[name]
            if digits is None:
                assert observed == value, (
                    f"rst={reset}, {name}: expected {value}, observed {observed}"
                )
            else:
                assert observed == value, (
                    f"rst={reset}, {name}: expected 0x{value:0{digits}X}, "
                    f"observed 0x{observed:0{digits}X}"
                )
