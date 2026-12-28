# Changes

## Unreleased

- Added light mode, keyboard-friendly filtering and 50-row pages to offline reports. Printing includes all matches, and JSON exports retain every result.

- Compare saved frontier reports with `--baseline` and enforce repeatable `--max-delta` budgets.

## 0.4.0

Added portable HTML reports with a searchable, sortable table, print support, full JSON export and exclusive output creation. Added --version and a project-specific SVG mark.

## 0.3.0

Attribute each instant of a trace to its deepest active operations. Use --frontier and optional repeatable --limit checks. The earlier output is unchanged when these flags are omitted.

## 0.2.0

Find hidden parallel work and the time uniquely occupied by each child span. Run with --concurrency to include this analysis.

## 0.1.0

Calculate exclusive span time when child operations overlap.
