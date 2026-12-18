import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_load_wb_sel(dut):
    """Smoke test: a legal load word drives wb_sel to the load-data code.

    Stimulus: instr = 0x00012083 (lw x1, 0(x2), opcode 0000011, funct3 010).
    Contract: class LD -> reg_write='1', wb_sel="10" (load data), alu_src='1',
    imm_sel="000", pc_src="00", mem_write='0', mem_width="10", load_sel="010".
    Only the single public input-to-output relation wb_sel is checked here.
    """
    # Drive every declared input port to a known value.
    dut.instr.value = 0x00012083
    dut.rs1_data.value = 0x00000000
    dut.rs2_data.value = 0x00000000

    # ctrl is purely combinational: let the delta cycles settle.
    await Timer(1, unit="ps")

    expected = 0x2  # wb_sel = "10" -> write back load data
    observed = int(dut.wb_sel.value)
    assert observed == expected, (
        "wb_sel for lw (0x00012083): expected 0x2 (\"10\", load data), "
        "observed 0x{:X}".format(observed)
    )
