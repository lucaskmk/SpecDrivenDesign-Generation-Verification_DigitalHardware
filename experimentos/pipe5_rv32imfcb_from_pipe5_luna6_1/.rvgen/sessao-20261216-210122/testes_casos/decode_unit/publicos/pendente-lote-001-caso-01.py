import cocotb
from cocotb.triggers import Timer
from cocotb.types import Logic

try:
    from rvgen.riscv_asm import assemble_rv32imb_zicond
except ImportError:
    from riscv_asm import assemble_rv32imb_zicond


def _instruction_word(value):
    if isinstance(value, bool):
        raise TypeError("Boolean is not an instruction encoding")
    if isinstance(value, int):
        return value & 0xFFFFFFFF
    if isinstance(value, bytes):
        if len(value) < 4:
            raise ValueError("Instruction encoding must contain at least 4 bytes")
        return int.from_bytes(value[:4], byteorder="little") & 0xFFFFFFFF
    if isinstance(value, str):
        text = value.strip()
        if len(text) == 32 and set(text) <= {"0", "1"}:
            return int(text, 2) & 0xFFFFFFFF
        try:
            return int(text, 0) & 0xFFFFFFFF
        except ValueError:
            return int(text, 16) & 0xFFFFFFFF
    if isinstance(value, (list, tuple)):
        if not value:
            raise ValueError("Assembler returned an empty instruction sequence")
        return _instruction_word(value[0])
    if isinstance(value, dict):
        preferred_keys = (
            "instruction",
            "encoding",
            "word",
            "machine_code",
            "machine",
            "instructions",
            "words",
            "program",
            "code",
            "bytes",
            "data",
        )
        for key in preferred_keys:
            if key in value:
                return _instruction_word(value[key])
        for key, item in value.items():
            if str(key).lower() not in {"labels", "symbols", "metadata"}:
                try:
                    return _instruction_word(item)
                except (TypeError, ValueError):
                    continue
        raise ValueError("Assembler result contains no instruction encoding")
    raise TypeError(f"Unsupported instruction encoding type: {type(value).__name__}")


def assemble_load_instruction():
    assembled = assemble_rv32imb_zicond("lw x7, -1234(x9)")
    return _instruction_word(assembled)


@cocotb.test()
async def invalid_validity_hides_load_decode(dut):
    dut.instr.value = assemble_load_instruction()

    expected = (0, 0, 0, 0, 0, 0, 0, 0)
    outputs = (
        dut.rs1_addr,
        dut.rs2_addr,
        dut.rd_addr,
        dut.imm_i,
        dut.imm_s,
        dut.uses_x_rs1,
        dut.uses_x_rs2,
        dut.is_load,
    )

    for validity in (0, Logic("X")):
        dut.valid.value = validity
        await Timer(1, unit="ns")

        observed = tuple(int(signal.value) for signal in outputs)
        assert observed == expected, (
            f"With valid={validity}, expected all decoded outputs to be zero; "
            f"observed {observed}"
        )
