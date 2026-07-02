'''Command line entry point for the transaction receipt parser.'''

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from receipt_parser import Receipt, ReceiptError, filter_failed, load_receipts


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog='receipt', description='Summarize gas used and log counts from receipt JSON.')
    parser.add_argument('receipts', type=Path, help='path to a JSON receipt archive')
    parser.add_argument('--failed-only', action='store_true', help='show only receipts with a failed status')
    parser.add_argument('--json', action='store_true', help='emit normalized receipts as JSON')
    return parser


def _row(receipt: Receipt) -> str:
    tx = receipt.transaction_hash or '(no hash)'
    if len(tx) > 24:
        tx = tx[:10] + '...' + tx[-10:]
    return f'{tx:<24} {receipt.block_number:>10} {receipt.status:<8} {receipt.gas_used:>12} {receipt.log_count:>5}'


def render_table(receipts: list[Receipt]) -> str:
    header = 'transaction'.ljust(24) + ' ' + 'block'.rjust(10) + ' ' + 'status'.ljust(8) + ' ' + 'gas used'.rjust(12) + ' ' + 'logs'.rjust(5)
    lines = [header, '-' * len(header)]
    lines.extend(_row(receipt) for receipt in receipts)
    if not receipts:
        lines.append('no receipts matched')
    return '\n'.join(lines)


def render_json(receipts: list[Receipt]) -> str:
    payload = [
        {
            'transaction_hash': receipt.transaction_hash,
            'block_number': receipt.block_number,
            'status': receipt.status,
            'gas_used': receipt.gas_used,
            'log_count': receipt.log_count,
        }
        for receipt in receipts
    ]
    return json.dumps(payload, indent=2, sort_keys=True)


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        receipts = load_receipts(args.receipts)
    except ReceiptError as exc:
        print(f'receipt: {exc}', file=sys.stderr)
        return 1
    if args.failed_only:
        receipts = filter_failed(receipts)
    output = render_json(receipts) if args.json else render_table(receipts)
    print(output)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
