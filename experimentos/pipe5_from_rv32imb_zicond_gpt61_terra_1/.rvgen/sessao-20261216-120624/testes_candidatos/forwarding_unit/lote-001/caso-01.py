import cocotb
from cocotb.triggers import Timer


def reference_model(inputs):
    wb_eligible = (
        inputs["mem_wb_valid"] == 1
        and inputs["mem_wb_reg_write"] == 1
        and inputs["mem_wb_rd"] != 0x00
    )
    mem_eligible = (
        inputs["ex_mem_valid"] == 1
        and inputs["ex_mem_reg_write"] == 1
        and inputs["ex_mem_mem_read"] == 0
        and inputs["ex_mem_rd"] != 0x00
    )

    def select(stage, operand):
        index = inputs[f"{stage}_rs{operand}_index"]
        data = inputs[f"{stage}_rs{operand}_data"]
        if index == 0x00:
            return 0x00000000
        if stage == "ex" and mem_eligible and index == inputs["ex_mem_rd"]:
            return inputs["ex_mem_value"]
        if wb_eligible and index == inputs["mem_wb_rd"]:
            return inputs["mem_wb_value"]
        return data

    return {
        "id_operand1": select("id", 1),
        "id_operand2": select("id", 2),
        "ex_operand1": select("ex", 1),
        "ex_operand2": select("ex", 2),
    }


@cocotb.test()
async def test_invalid_mem_wb_id_fallback(dut):
    inputs = {
        "id_rs1_index": 0x03,
        "id_rs2_index": 0x04,
        "id_rs1_data": 0x11111111,
        "id_rs2_data": 0x22222222,
        "ex_rs1_index": 0x05,
        "ex_rs2_index": 0x06,
        "ex_rs1_data": 0x33333333,
        "ex_rs2_data": 0x44444444,
        "ex_mem_valid": 0,
        "ex_mem_reg_write": 0,
        "ex_mem_mem_read": 0,
        "ex_mem_rd": 0x07,
        "ex_mem_value": 0x55555555,
        "mem_wb_valid": 0,
        "mem_wb_reg_write": 1,
        "mem_wb_rd": 0x03,
        "mem_wb_value": 0xA5A55A5A,
    }

    for name, value in inputs.items():
        getattr(dut, name).value = value

    await Timer(1, unit="ns")

    observed_id = int(dut.id_operand1.value)
    expected_id = inputs["id_rs1_data"]
    assert observed_id == expected_id, (
        f"id_operand1: expected 0x{expected_id:08X}, "
        f"observed 0x{observed_id:08X}"
    )

    for name, expected in reference_model(inputs).items():
        observed = int(getattr(dut, name).value)
        assert observed == expected, (
            f"{name}: expected 0x{expected:08X}, observed 0x{observed:08X}"
        )
