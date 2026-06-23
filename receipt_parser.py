'''Normalize Ethereum-style transaction receipts from JSON archives.'''

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable


class ReceiptError(ValueError):
    '''Raised when a receipt file cannot be normalized.'''


@dataclass(frozen=True)
class Receipt:
    transaction_hash: str
    block_number: int
    status: str
    gas_used: int
    log_count: int


def parse_quantity(value: Any, field: str) -> int:
    if value is None:
        return 0
    if isinstance(value, bool):
        return int(value)
    if isinstance(value, int):
        if value < 0:
            raise ReceiptError(f'{field} must be non-negative')
        return value
    if isinstance(value, str):
        text = value.strip()
        if not text:
            return 0
        try:
            number = int(text, 16) if text.lower().startswith('0x') else int(text, 10)
        except ValueError as exc:
            raise ReceiptError(f'{field} is not a quantity: {value!r}') from exc
        if number < 0:
            raise ReceiptError(f'{field} must be non-negative')
        return number
    raise ReceiptError(f'{field} has unsupported type: {type(value).__name__}')


def parse_status(value: Any) -> str:
    if value is None:
        return 'unknown'
    if isinstance(value, bool):
        return 'success' if value else 'failed'
    if isinstance(value, int):
        if value == 1:
            return 'success'
        if value == 0:
            return 'failed'
        return 'unknown'
    if isinstance(value, str):
        text = value.strip().lower()
        if text in {'0x1', '1', 'true', 'success', 'succeeded'}:
            return 'success'
        if text in {'0x0', '0', 'false', 'failed', 'failure', 'reverted'}:
            return 'failed'
        return 'unknown'
    return 'unknown'


def _receipt_items(payload: Any) -> list[dict[str, Any]]:
    if isinstance(payload, list):
        items = payload
    elif isinstance(payload, dict):
        if isinstance(payload.get('receipts'), list):
            items = payload['receipts']
        elif isinstance(payload.get('result'), list):
            items = payload['result']
        else:
            items = [payload]
    else:
        raise ReceiptError('receipt file must contain an object or array')
    if not all(isinstance(item, dict) for item in items):
        raise ReceiptError('each receipt must be a JSON object')
    return items


def normalize_receipt(item: dict[str, Any]) -> Receipt:
    tx_hash = item.get('transactionHash') or item.get('tx_hash') or item.get('hash') or ''
    if not isinstance(tx_hash, str):
        tx_hash = str(tx_hash)
    block = item.get('blockNumber', item.get('block_number', 0))
    logs = item.get('logs', [])
    if logs is None:
        logs = []
    if not isinstance(logs, list):
        raise ReceiptError('logs must be an array')
    gas = item.get('gasUsed', item.get('gas_used', item.get('gas', 0)))
    return Receipt(
        transaction_hash=tx_hash.strip(),
        block_number=parse_quantity(block, 'blockNumber'),
        status=parse_status(item.get('status')),
        gas_used=parse_quantity(gas, 'gasUsed'),
        log_count=len(logs),
    )


def load_receipts(path: str | Path) -> list[Receipt]:
    source = Path(path)
    try:
        payload = json.loads(source.read_text(encoding='utf-8'))
    except OSError as exc:
        raise ReceiptError(f'cannot read {source}: {exc}') from exc
    except json.JSONDecodeError as exc:
        raise ReceiptError(f'invalid JSON in {source}: {exc}') from exc
    return [normalize_receipt(item) for item in _receipt_items(payload)]


def filter_failed(receipts: Iterable[Receipt]) -> list[Receipt]:
    return [receipt for receipt in receipts if receipt.status == 'failed']
