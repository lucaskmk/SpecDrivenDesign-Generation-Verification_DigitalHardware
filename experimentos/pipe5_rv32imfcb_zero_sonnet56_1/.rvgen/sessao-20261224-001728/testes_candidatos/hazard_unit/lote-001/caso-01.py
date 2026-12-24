import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_mem_index_match_without_write_enable_does_not_forward(dut):
    """An EX/MEM index equal to ex_rs1 must not forward if EX/MEM writes no register."""
    inputs = {
        "id_rs1": 0x09,
        "id_rs2": 0x12,
        "id_rs3": 0x14,
        "id_use_rs1": 0,
        "id_use_rs2": 0,
        "id_use_frs1": 0,
        "id_use_frs2": 0,
        "id_use_frs3": 0,
        "ex_rs1": 0x09,
        "ex_rs2": 0x12,
        "ex_rs3": 0x14,
        "ex_use_frs1": 0,
        "ex_use_frs2": 0,
        "ex_rd": 0x03,
        "ex_is_load": 0,
        "ex_x_we": 0,
        "ex_f_we": 0,
        # Destination still matches ex_rs1, but neither register space is written.
        "mem_rd": 0x09,
        "mem_x_we": 0,
        "mem_f_we": 0,
        "wb_rd": 0x0C,
        "wb_x_we": 0,
        "wb_f_we": 0,
    }
    for name, value in inputs.items():
        getattr(dut, name).value = value

    await Timer(1, unit="ns")

    vector = ", ".join(f"{name}=0x{value:X}" for name, value in inputs.items())
    expected = {
        "fwd_a": 0x0,
        "fwd_b": 0x0,
        "fwd_c": 0x0,
        "load_use_stall": 0x0,
    }
    for name, want in expected.items():
        observed = int(getattr(dut, name).value)
        assert observed == want, (
            f"{name}: expected 0x{want:X}, observed 0x{observed:X}; inputs: {vector}"
        )
