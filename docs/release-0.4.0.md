# SpanResidue 0.4.0

Measure exclusive span time, sibling overlap and wall-time shares across concurrent operations.

## Highlights

- Attribute each instant of a trace to its deepest active operations.
- Save a portable offline report with --html. Filter and sort operations by attributed time, inspect the original JSON, or print the results.
- Use --limit to apply repeatable numeric ceilings with distinct exit codes for findings and invalid inputs.
- Updated documentation, tested examples and a dedicated project mark.

## Getting started

Download and extract the source archive. Run this command from its root with Python 3.11 or newer.

~~~sh
python spanresidue.py spans.json --frontier --html review.html
~~~

Read and parse overlap for 20 units. Each receives ten of those units, so the combined attribution still matches the 100-unit trace.

## Compatibility

Existing invocations retain JSON on standard output. Keep the entire source folder together. No third-party runtime packages are needed. Reports contain the full analysis and should be shared only with authorized readers.

Use one clock domain per file. Reconcile skewed timestamps before analysis and investigate unexpected overlap against the source trace.
