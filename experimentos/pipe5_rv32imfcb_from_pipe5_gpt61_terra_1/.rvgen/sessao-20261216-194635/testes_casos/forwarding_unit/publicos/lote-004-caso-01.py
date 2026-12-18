import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_ex_mem_cross_bank_mismatch(dut):
    inputs = {
        "id_index1": 0x00, "id_index2": 0x00, "id_index3": 0x00,
        "ex_index1": 0x05, "ex_index2": 0x00, "ex_index3": 0x00,
        "id_kind1": 0x0, "id_kind2": 0x0, "id_kind3": 0x0,
        "ex_kind1": 0x1, "ex_kind2": 0x0, "ex_kind3": 0x0,
        "id_data1": 0x00000000, "id_data2": 0x00000000,
        "id_data3": 0x00000000,
        "ex_data1": 0x11223344, "ex_data2": 0x00000000,
        "ex_data3": 0x00000000,
        "ex_mem_valid": 1, "ex_mem_mem_read": 0,
        "ex_mem_kind": 0x2, "ex_mem_rd": 0x05,
        "ex_mem_value": 0xA5B6C7D8,
        "mem_wb_valid": 0, "mem_wb_kind": 0x0,
        "mem_wb_rd": 0x00, "mem_wb_value": 0x00000000,
    }

    for name, value in inputs.items():
        getattr(dut, name).value = value

    def eligible(stage):
        kind = inputs[f"{stage}_kind"]
        return (
            inputs[f"{stage}_valid"] == 1
            and kind in (0x1, 0x2)
            and not (kind == 0x1 and inputs[f"{stage}_rd"] == 0x00)
            and (stage != "ex_mem" or inputs["ex_mem_mem_read"] == 0)
        )

    def expected_operand(stage, number):
        kind = inputs[f"{stage}_kind{number}"]
        index = inputs[f"{stage}_index{number}"]
        if kind not in (0x1, 0x2) or (kind == 0x1 and index == 0x00):
            return 0x00000000

        producers = ("ex_mem", "mem_wb") if stage == "ex" else ("mem_wb",)
        for producer in producers:
            if (
                eligible(producer)
                and inputs[f"{producer}_kind"] == kind
                and inputs[f"{producer}_rd"] == index
            ):
                return inputs[f"{producer}_value"]
        return inputs[f"{stage}_data{number}"]

    await Timer(1, unit="ns")

    for stage in ("id", "ex"):
        for number in (1, 2, 3):
            name = f"{stage}_operand{number}"
            expected = expected_operand(stage, number)
            observed = int(getattr(dut, name).value)
            assert observed == expected, (
                f"{name}: expected 0x{expected:08X}, observed 0x{observed:08X}"
            )
