import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_integer_load_use_on_id_rs1_asserts_stall(dut):
    """An integer load in EX writing the register read by ID rs1 asserts load_use_stall."""
    # Normative baseline indices with a single change: the EX instruction is an
    # integer load whose nonzero destination equals id_rs1, read as integer.
    inputs = {
        "id_rs1": 0x09,
        "id_rs2": 0x12,
        "id_rs3": 0x14,
        "id_use_rs1": 1,
        "id_use_rs2": 0,
        "id_use_frs1": 0,
        "id_use_frs2": 0,
        "id_use_frs3": 0,
        "ex_rs1": 0x09,
        "ex_rs2": 0x12,
        "ex_rs3": 0x14,
        "ex_use_frs1": 0,
        "ex_use_frs2": 0,
        "ex_rd": 0x09,
        "ex_is_load": 1,
        "ex_x_we": 1,
        "ex_f_we": 0,
        "mem_rd": 0x03,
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
    expected_outputs = {
        "load_use_stall": 0x1,
        "fwd_a": 0x0,
        "fwd_b": 0x0,
        "fwd_c": 0x0,
    }
    for name, expected in expected_outputs.items():
        observed = int(getattr(dut, name).value)
        assert observed == expected, (
            f"{name}: expected 0x{expected:X}, observed 0x{observed:X}; "
            f"inputs: {vector}"
        )
