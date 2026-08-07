# tx-receipt-parser

`tx-receipt-parser` reads Ethereum-style transaction receipt JSON from log archives and prints gas used plus log counts. It is a small stdlib-only tool for spot checks, failed-transaction triage, and archive audits.

## What it does

- Accepts a JSON array, a single receipt object, or an object with `receipts` or `result` arrays.
- Normalizes hex and decimal quantities such as `gasUsed`, `blockNumber`, and `status`.
- Reports status as `success`, `failed`, or `unknown`; `--failed-only` keeps only explicit failures.
- Counts entries in `logs` without decoding event data.
- Prints a fixed-width table by default; `--json` emits normalized records.

## Usage

```sh
python receipt_cli.py receipts.json --failed-only
```

Sample output:

```text
transaction                  block status      gas used  logs
-------------------------------------------------------------
0xabc...123                     16 failed        21000     2
```

With `--json`, the same records are written as an indented JSON array.

## Edge cases

- Missing `logs` is treated as an empty array.
- Missing gas or block values default to `0`.
- Unknown status values are shown as `unknown` and are not selected by `--failed-only`.
- Invalid JSON or unreadable files exit with status `1` and a message on stderr.
- An empty match set exits with status `0` so archive sweeps can run unattended.

## Tests

```sh
python -m unittest discover -s tests
```

The parser is intentionally read-only: it does not fetch from a node, decode ABI data, or modify the source archive.
