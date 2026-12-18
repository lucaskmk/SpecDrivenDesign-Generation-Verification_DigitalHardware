import cocotb
from cocotb.triggers import Timer


def reference(inputs):
    wb_eligible = (
        inputs["mem_wb_valid"]
        and inputs["mem_wb_reg_write"]
        and inputs["mem_wb_rd"] != 0x00
    )
    mem_eligible = (
        inputs["ex_mem_valid"]
        and inputs["ex_mem_reg_write"]
        and not inputs["ex_mem_mem_read"]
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
        f"{stage}_operand{operand}": select(stage, operand)
        for stage in ("id", "ex")
        for operand in (1, 2)
    }


@cocotb.test()
async def test_disabled_mem_wb_write_does_not_forward_to_id(dut):
    inputs = {
        "id_rs1_index": 0x09,
        "id_rs2_index": 0x0A,
        "id_rs1_data": 0x10203040,
        "id_rs2_data": 0x21314151,
        "ex_rs1_index": 0x0B,
        "ex_rs2_index": 0x0C,
        "ex_rs1_data": 0x32425262,
        "ex_rs2_data": 0x43536373,
        "ex_mem_valid": 0,
        "ex_mem_reg_write": 0,
        "ex_mem_mem_read": 0,
        "ex_mem_rd": 0x0D,
        "ex_mem_value": 0x54647484,
        "mem_wb_valid": 1,
        "mem_wb_reg_write": 0,
        "mem_wb_rd": 0x09,
        "mem_wb_value": 0x65758595,
    }

    for name, value in inputs.items():
        getattr(dut, name).value = value

    await Timer(1, unit="ns")

    expected = reference(inputs)
    for name, value in expected.items():
        observed = int(getattr(dut, name).value)
        assert observed == value, (
            f"{name}: expected 0x{value:08X}, observed 0x{observed:08X}"
        )
