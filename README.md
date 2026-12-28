<p align="center"><img src="assets/logo.svg" width="90" height="90" alt="SpanResidue logo"></p>
<h1 align="center">SpanResidue</h1>
<p align="center">Measure exclusive span time, sibling overlap and wall-time shares across concurrent operations.</p>
<p align="center"><a href="#quick-start">Quick start</a> · <a href="#reading-the-report">Report guide</a> · <a href="docs/reference.md">Reference</a> · <a href="CHANGELOG.md">Changes</a> · <a href="LICENSE">MIT license</a></p>

## About

Adding child durations can give a total longer than the request itself. SpanResidue sweeps the span boundaries, identifies the deepest active operations and divides each interval among them. This gives a time budget that can be reconciled with the trace.

SpanResidue is a local Python tool from Magnexis. You can pipe results into another process, check a threshold in a build or send a colleague a self-contained HTML report. Analysis runs on your machine without a server, an account or third-party runtime packages.

![SpanResidue offline report showing operations by attributed time from the supplied fixture](assets/report.png)

## Quick start

Use Python 3.11 or newer on Windows, macOS or Linux. Download the [release source](https://github.com/theworker02/SpanResidue/releases/latest) and extract it, or clone the repository.

~~~sh
git clone https://github.com/theworker02/SpanResidue.git
cd SpanResidue
python spanresidue.py --version
~~~

From the repository root, run the small synthetic example first.

~~~sh
python spanresidue.py spans.json
~~~

To inspect the execution timeline results, run

~~~sh
python spanresidue.py spans.json --frontier --limit parallel=20 --html review.html
~~~

Open the new file in your browser. The terminal still prints JSON. A report cannot replace an existing file, so choose a different filename for the next run. If your system uses python3 or py, substitute that executable for python.

## Reading the report

Read and parse overlap for 20 units. Each receives ten of those units, so the combined attribution still matches the 100-unit trace.

The screenshot uses this same example. The table shows **operations by attributed time**. Use the column headings to sort, type in the filter to narrow the rows, or expand the JSON to inspect the complete analysis. Bars compare the absolute values in the second column. The numbers retain their signs. **Save JSON** always exports the full result. **Print report** uses the visible table.

Use one clock domain per file. Reconcile skewed timestamps before analysis and investigate unexpected overlap against the source trace.

## Input contract

Pass a JSON list of spans with unique string id, optional parent id and integer start/end in one time unit. Children must fall inside parents. Exclusive time subtracts the union of direct child intervals. This measures wall time, not CPU usage.

See the [command reference](docs/reference.md) for assumptions, output fields, and the interpretation of edge cases. The [example JSON](example-report.json) is a complete result you can use to develop an integration.

## Choosing an analysis

### Execution timeline

A frontier contains active spans with no active child. Each segment splits wall time equally among the frontier. This prevents parent and child spans from claiming the same time. The ranking distinguishes solo work from shared work and includes a path to each operation. Independent roots are treated as concurrent within one trace.

The example gives read 20 units alone and half of a 20-unit overlap. Its attributed total is 30. The sum of attributed time should equal busy time within rounding error. The segments are observations of overlap, not a causal critical path. Memory grows with the number of active IDs emitted per segment.

### Find hidden parallel work and the time uniquely occupied by each child span

~~~sh
python spanresidue.py spans.json --concurrency
~~~

For each parent the report gives a histogram of direct child concurrency, peak simultaneous children, redundant wall-time counting and per-child time with no competing sibling. The sample has 20 units of overlap. Removing the read span would expose 20 units of the parent's timeline. This is observational overlap, not a latency prediction or proof of causality.

The sweep treats intervals as half-open. Zero-duration children consume no time and nested children count only at their own parent.

The selectors can be combined in one invocation. The default mode reports an index of sections in HTML. Use the frontier option to see the dedicated table shown above.

## Compare repeat runs

Save a known-good result once. On later runs, keep the baseline and replace the
sample input with the next measurement.

~~~sh
python spanresidue.py spans.json --frontier > baseline.json
python spanresidue.py spans.json --frontier --baseline baseline.json --max-delta parallel=0
~~~

Use the same time units and comparable operations. More parallel time can be desirable, so choose a budget only when overlap is a constraint.

The `changes` object lists previous, current and signed delta values for numeric
fields in `frontier`. Repeat `--max-delta FIELD=MAX` to cap multiple increases.
Equality passes. A failed delta or absolute `--limit` exits 1 after emitting the
report. Missing or incompatible reports, nonnumeric metrics and files over
16 MiB exit 2. Keep baseline files separate from output redirection.

## Build checks

Use repeatable limits when a result should affect a build. Each check uses a numeric field in the frontier object. Equality passes. Base your threshold on representative inputs. The value below intentionally fails against the bundled sample.

~~~sh
python spanresidue.py spans.json --frontier --limit parallel=19
~~~

| Status | Meaning | Action |
| --- | --- | --- |
| 0 | Analysis completed and all supplied limits passed | Read the JSON before interpreting findings |
| 1 | A measured value exceeded a limit | Inspect the checks array and the report |
| 2 | A command, input or file operation was invalid | Read standard error and correct the invocation |

## Troubleshooting

- **The output file already exists.** Choose a fresh path with an .html suffix in a writable folder.
- **A field is missing.** Check the selector and compare your result with the example. The default command omits optional analyses.
- **The report opens without the interactive table.** Allow local scripts for this trusted file or use the JSON section. The report makes no network requests.
- **A fixture cannot be found.** Run the command from the extracted project directory. Keep the Python modules and assets folder together.

## Development

~~~sh
python -m unittest -v
python spanresidue.py --help
~~~

Start with [the contribution guide](CONTRIBUTING.md) for repository structure and validation steps. Read [security and data handling](SECURITY.md) before sharing inputs or reports.

## License

Released under the [MIT License](LICENSE) by Magnexis.
