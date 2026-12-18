import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32i


@cocotb.test()
async def test_addi_sequential_pc_depends_on_pc(dut):
    program = assemble_rv32i("""
        addi x1, x2, 45
        addi x1, x2, 45
    """)

    first_pc = 0x00000000
    rs1 = 0x12345678
    rs2 = 0x89ABCDEF
    immediate = 45

    dut.rst.value = 0
    dut.pc.value = first_pc
    dut.instr.value = program[first_pc]
    dut.rs1_data.value = rs1
    dut.rs2_data.value = rs2
    dut.data_read_data.value = 0x76543210

    previous_other_outputs = None
    for pc in (first_pc, 0x00000004):
        dut.pc.value = pc
        await Timer(1, unit="ns")

        # Both program locations contain the same instruction, held fixed.
        assert program[int(dut.pc.value)] == int(dut.instr.value), (
            f"Expected instruction {program[pc]:#010x}, "
            f"observed {int(dut.instr.value):#010x}"
        )

        expected = {
            "next_pc": pc + 4,
            "rd_write": 1,
            "rd_data": (rs1 + immediate) & 0xFFFFFFFF,
            "data_addr": 0x00000000,
            "data_write": 0,
            "data_width": 0x2,
            "data_write_data": rs2,
        }
        observed = {name: int(getattr(dut, name).value) for name in expected}
        for name, value in expected.items():
            assert observed[name] == value, (
                f"{name} at PC {pc:#010x}: expected {value:#010x}, "
                f"observed {observed[name]:#010x}"
            )

        other_outputs = {
            name: value for name, value in observed.items() if name != "next_pc"
        }
        if previous_other_outputs is not None:
            assert other_outputs == previous_other_outputs, (
                f"Expected unchanged outputs {previous_other_outputs}, "
                f"observed {other_outputs}"
            )
        previous_other_outputs = other_outputs
