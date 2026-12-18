## Publica — incremento 6

Behavior: A valid ADDI selects its specified operation code.
Coverage gap: The exact operation code for a legal ADDI has no public-port witness.
Prerequisites: The FENCE smoke test witnesses an operation code for a legal instruction.; Existing ADDI assertions witness source-index routing and a negative immediate through declared ports.; Assertions on uses_rs1, uses_rs2, reg_write and is_div are not evidence for this interface because those ports are not declared.
New factor: ADDI operation selection
Stimulus: A legal ADDI with a nonzero integer source and destination and a negative immediate.
Support/witness path: None; the focal behavior is directly observable.
Public observations: operation equals 0x50.
Forbidden: Do not access undeclared ports or internal signals.; Do not count legacy control-port assertions as evidence for typed kinds.; Do not use illegal or malformed instruction encodings.

## Publica — incremento 7

Behavior: A valid ADDI marks its first source as an integer register.
Coverage gap: Integer source-kind annotation for ADDI is not observed through the declared interface.
Prerequisites: The suite observes ADDI operation selection and first-source index routing.; Legacy assertions on uses_rs1, uses_rs2, reg_write, and is_div are not public-port witnesses: those ports are absent from the declared interface. Their reported passing status is inconsistent with that interface.
New factor: Integer first-source kind
Stimulus: A valid canonical ADDI with a nonzero integer source register, expressed as legal assembly.
Support/witness path: None required.
Public observations: src1_kind identifies an integer register.
Forbidden: Accessing internal signals or undeclared legacy ports; Treating legacy source-use controls as evidence of the typed source kind; Using illegal or malformed instruction encodings; Counting unrelated output checks as newly covered behavior

## Publica — incremento 8

Behavior: A valid ADDI with a nonzero destination marks that destination as an integer register.
Coverage gap: Integer destination kind for a valid arithmetic instruction
Prerequisites: The suite directly witnesses ADDI operation selection and integer source kind.; The suite also contains public-port assertions for ADDI raw indices and negative I immediates, bubble immediate and memory defaults, and FENCE NOP operation selection.; Legacy assertions on uses_rs1, uses_rs2, reg_write, and is_div are not witnesses for this public interface.
New factor: Integer destination kind
Stimulus: A valid ADDI with a nonzero integer source, a nonzero integer destination, and a small positive immediate, expressible using the required assembler.
Support/witness path: None; the destination kind is directly observable.
Public observations: Assert that dst_kind identifies an integer register.
Forbidden: Do not inspect internal signals or use undeclared legacy ports.; Do not add unrelated instruction classes or invalid encodings to this case.; Do not count other strategy claims as covered by this observation.

## Publica — incremento 9

Behavior: A used integer source remains marked as an integer source when its register index is zero.
Coverage gap: Integer source-kind marking when the encoded source is x0.
Prerequisites: A valid ADDI with a nonzero source has a public witness for integer src1_kind.; Raw ADDI source-index routing and ADDI operation selection have public witnesses.; The earlier x0-source case checks undeclared uses_rs1, not src1_kind; as written, its claimed passing status conflicts with the declared interface.
New factor: Used integer source at index zero.
Stimulus: A valid assembled ADDI with x0 as its source, a nonzero destination, and a legal negative immediate.
Support/witness path: None needed; the focal behavior is directly observable.
Public observations: rs1_index identifies x0.; src1_kind identifies an integer register source.
Forbidden: Accessing undeclared ports or implementation internals.; Treating the earlier uses_rs1 assertion as public-port evidence.; Using an illegal or malformed instruction.

