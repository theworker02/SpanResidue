# SpanResidue

**Find hidden parallel work and the time uniquely occupied by each child span.**

## Try the advanced analysis

~~~sh
python spanresidue.py spans.json --concurrency
~~~

For each parent the report gives a histogram of direct child concurrency, peak simultaneous children, redundant wall-time counting and per-child time with no competing sibling. The sample has 20 units of overlap. Removing the read span would expose 20 units of the parent's timeline. This is observational overlap, not a latency prediction or proof of causality.

The sweep treats intervals as half-open. Zero-duration children consume no time and nested children count only at their own parent.

The extra report appears under "concurrency". Omit --concurrency for the original JSON shape. For Python callers, call analyze first to validate the inputs, then call concurrency with the same paths.

<details>
<summary>Example output for the concurrency field</summary>

~~~json
{
  "root": {
    "histogram": {
      "0": 30,
      "1": 50,
      "2": 20
    },
    "peak": 2,
    "solo": {
      "read": 20,
      "parse": 30
    },
    "double_counted_time": 20
  }
}
~~~

</details>

## Basic usage

From this directory on Windows, macOS or Linux with Python 3.11+.

```sh
python spanresidue.py spans.json
python -m unittest -v
```

## Baseline input and interpretation

Pass a JSON list of spans with unique string id, optional parent id and integer start/end in one time unit. Children must fall inside parents. Exclusive time subtracts the union of direct child intervals. This measures wall time, not CPU usage.

## Integration

Import `analyze` from `spanresidue` and pass pathlib.Path objects in the same order as the CLI. The CLI writes JSON to stdout and exits 0 on analysis, including findings. Invalid input exits 2. Use the JSON fields to set your own automation policy.

## Scope

Version 0.2.0. Uses only the Python standard library. Use trusted, bounded files and treat reports as potentially sensitive. Examples are synthetic. No network access or telemetry.

MIT © 2026 Magnexis
