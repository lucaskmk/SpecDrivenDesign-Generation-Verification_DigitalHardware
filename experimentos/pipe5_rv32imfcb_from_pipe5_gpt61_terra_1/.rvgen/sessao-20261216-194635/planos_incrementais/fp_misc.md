## Publica — incremento 1

Behavior: FCLASS returns the quiet-NaN one-hot classification with zero flags.
Coverage gap: FCLASS classification of a quiet NaN
Prerequisites: The passing suite witnesses a raw FMV.X.W copy of a quiet NaN with its payload preserved and flags clear.
New factor: Quiet-NaN classification
Stimulus: Select FCLASS using the same quiet-NaN operand, unused second operand, and rounding mode as the passing move case.
Support/witness path: None required; the classification is directly observable.
Public observations: The complete result has only classification bit 9 set, and all flags are zero.
Forbidden: Do not inspect internals, add a clock, or treat the existing raw-move witness as new coverage.

## Publica — incremento 2

Behavior: Changing the unused second operand must not affect the raw move result or flags.
Coverage gap: Independence of FMV.X.W from operand2.
Prerequisites: The passing FMV.X.W test witnesses an exact quiet-NaN payload copy with zero flags when operand2 is zero.; The passing FCLASS test witnesses quiet-NaN classification with zero flags.
New factor: Variation of the unused second operand.
Stimulus: FMV.X.W with the same primary quiet-NaN payload and rounding mode as the passing smoke test, with zero and nonzero secondary operands.
Support/witness path: Use the existing zero-secondary-operand case as the baseline; the nonzero-secondary-operand case is the new witness.
Public observations: For each secondary operand, the entire result equals the primary operand.; For each secondary operand, the entire flags output is zero.
Forbidden: Do not inspect internal signals or assume retained state.; Do not count this case as evidence for other unary operations.; Do not change the operation, primary operand, or rounding mode between the compared inputs.

## Publica — incremento 3

Behavior: FCLASS returns the signaling-NaN one-hot result with zero flags.
Coverage gap: FCLASS classification of a signaling NaN.
Prerequisites: The passing suite witnesses raw FMV.X.W copying of a quiet NaN with zero flags.; The passing suite witnesses FCLASS classification of that quiet NaN.; The passing suite witnesses FMV.X.W ignoring operand2 for two values.; The broader operation, rounding, boundary, and random strategy claims do not yet have adequate evidence.
New factor: Distinguishing a signaling NaN from a quiet NaN during classification.
Stimulus: Select FCLASS with a signaling NaN having the same sign and remaining payload as the previously tested quiet NaN; retain the previous unused operand and rounding mode.
Support/witness path: None required; the passing quiet-NaN classification is the baseline.
Public observations: The complete result contains only the signaling-NaN classification bit.; The complete flags output is zero.
Forbidden: Inspecting internal signals or retained state.; Treating the support baseline as newly covered behavior.; Requiring an illegal or reserved instruction encoding.

## Publica — incremento 4

Behavior: FCLASS returns the positive-zero classification with no exception flags.
Coverage gap: FCLASS classification of positive zero has no public-port witness.
Prerequisites: FCLASS quiet-NaN and signaling-NaN classifications already have public-port witnesses.; FMV.X.W raw quiet-NaN copying and its independence from operand2 already have public-port witnesses.
New factor: Positive-zero classification
Stimulus: Select FCLASS with positive zero as operand1, an arbitrary fixed operand2, and a valid rounding mode.
Support/witness path: None needed; the classification is directly observable.
Public observations: The entire result is one-hot at the positive-zero classification bit.; All flags are zero.
Forbidden: Do not inspect internal signals.; Do not add other classification cases or operation classes to this case.; Do not count existing witnesses as complete coverage of their strategy sections.

