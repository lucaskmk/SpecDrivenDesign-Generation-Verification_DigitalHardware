import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_wb_integer_forward_to_fwd_a(dut):
    """An integer write held only in MEM/WB selects the MEM/WB result on fwd_a."""
    inputs = {
        # ID stage: no source is marked as used
        "id_rs1": 0x09,
        "id_rs2": 0x12,
        "id_rs3": 0x14,
        "id_use_rs1": 0,
        "id_use_rs2": 0,
        "id_use_frs1": 0,
        "id_use_frs2": 0,
        "id_use_frs3": 0,
        # EX stage: integer sources, not a load
        "ex_rs1": 0x09,
        "ex_rs2": 0x12,
        "ex_rs3": 0x14,
        "ex_use_frs1": 0,
        "ex_use_frs2": 0,
        "ex_rd": 0x03,
        "ex_is_load": 0,
        "ex_x_we": 0,
        "ex_f_we": 0,
        # EX/MEM: neither matches nor writes
        "mem_rd": 0x03,
        "mem_x_we": 0,
        "mem_f_we": 0,
        # MEM/WB: integer write matching ex_rs1
        "wb_rd": 0x09,
        "wb_x_we": 1,
        "wb_f_we": 0,
    }

    for name, value in inputs.items():
        getattr(dut, name).value = value

    await Timer(1, unit="ns")

    expected = {
        "fwd_a": 0x2,
        "fwd_b": 0x0,
        "fwd_c": 0x0,
        "load_use_stall": 0x0,
    }
    vector = ", ".join(f"{name}=0x{value:X}" for name, value in inputs.items())

    for name, want in expected.items():
        observed = int(getattr(dut, name).value)
        assert observed == want, (
            f"{name}: expected 0x{want:X}, observed 0x{observed:X}; inputs: {vector}"
        )
