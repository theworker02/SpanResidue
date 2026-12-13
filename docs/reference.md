# SpanResidue reference

## Workflow

1. Run the baseline command to validate the inputs and establish a reference.
2. Enable the dedicated analysis and review its numeric fields.
3. Apply limits only after checking the units and missing-value conventions.
4. Archive the JSON with the tool version and input provenance. An HTML report retains its JSON, even when rows are filtered out.

| Purpose | Command |
| --- | --- |
| Baseline | python spanresidue.py spans.json |
| Alternative analysis | python spanresidue.py spans.json --concurrency |
| Execution timeline | python spanresidue.py spans.json --frontier |

## Input boundaries

Pass a JSON list of spans with unique string id, optional parent id and integer start/end in one time unit. Children must fall inside parents. Exclusive time subtracts the union of direct child intervals. This measures wall time, not CPU usage.

A frontier contains active spans with no active child. Each segment splits wall time equally among the frontier. This prevents parent and child spans from claiming the same time. The ranking distinguishes solo work from shared work and includes a path to each operation. Independent roots are treated as concurrent within one trace.

The example gives read 20 units alone and half of a 20-unit overlap. Its attributed total is 30. The sum of attributed time should equal busy time within rounding error. The segments are observations of overlap, not a causal critical path. Memory grows with the number of active IDs emitted per segment.

## Report fields

The frontier object drives the interactive view. The summary uses busy, parallel, peak. The table displays id, attributed, solo, shared. Search operates on displayed cells. Long lists may be easier to process directly from JSON.

Read and parse overlap for 20 units. Each receives ten of those units, so the combined attribution still matches the 100-unit trace.

## Python usage

~~~python
from pathlib import Path
from spanresidue import analyze
from spanresidue_analysis import frontier

baseline = analyze(Path("spans.json"))
report = frontier(Path("spans.json"))
print(report["parallel"])
~~~

Use analyze before the optional function so the baseline input validation runs. Library calls raise exceptions instead of returning command exit codes.

## Interpreting results

Use one clock domain per file. Reconcile skewed timestamps before analysis and investigate unexpected overlap against the source trace.

For each parent the report gives a histogram of direct child concurrency, peak simultaneous children, redundant wall-time counting and per-child time with no competing sibling. The sample has 20 units of overlap. Removing the read span would expose 20 units of the parent's timeline. This is observational overlap, not a latency prediction or proof of causality.

The sweep treats intervals as half-open. Zero-duration children consume no time and nested children count only at their own parent.

## Report handling

Use --html with a new destination. The page embeds its logo and data and can be opened without this checkout. Numeric display values are rounded for readability. The embedded JSON preserves the original serialized precision. The report contains no remote dependencies.
