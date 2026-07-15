import json
import tempfile
import unittest
from pathlib import Path

from receipt_parser import ReceiptError, filter_failed, load_receipts, normalize_receipt, parse_quantity, parse_status


class QuantityTests(unittest.TestCase):
    def test_hex_and_decimal(self):
        self.assertEqual(parse_quantity('0x2a', 'gas'), 42)
        self.assertEqual(parse_quantity('42', 'gas'), 42)
        self.assertEqual(parse_quantity(None, 'gas'), 0)

    def test_rejects_negative(self):
        with self.assertRaises(ReceiptError):
            parse_quantity(-1, 'gas')

    def test_rejects_garbage(self):
        with self.assertRaises(ReceiptError):
            parse_quantity('nope', 'gas')


class StatusTests(unittest.TestCase):
    def test_known_statuses(self):
        self.assertEqual(parse_status('0x1'), 'success')
        self.assertEqual(parse_status('0x0'), 'failed')
        self.assertEqual(parse_status(True), 'success')
        self.assertEqual(parse_status(False), 'failed')

    def test_unknown_status(self):
        self.assertEqual(parse_status('0x2'), 'unknown')
        self.assertEqual(parse_status(None), 'unknown')


class NormalizeTests(unittest.TestCase):
    def test_normalizes_common_fields(self):
        receipt = normalize_receipt(
            {
                'transactionHash': '0xabc',
                'blockNumber': '0x10',
                'gasUsed': '0x5208',
                'status': '0x1',
                'logs': [{'index': 0}, {'index': 1}],
            }
        )
        self.assertEqual(receipt.transaction_hash, '0xabc')
        self.assertEqual(receipt.block_number, 16)
        self.assertEqual(receipt.gas_used, 21000)
        self.assertEqual(receipt.log_count, 2)

    def test_failed_filter(self):
        receipts = [
            normalize_receipt({'status': '0x1', 'logs': []}),
            normalize_receipt({'status': '0x0', 'logs': []}),
        ]
        self.assertEqual(len(filter_failed(receipts)), 1)


class LoadTests(unittest.TestCase):
    def test_loads_wrapped_receipts(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'receipts.json'
            path.write_text(json.dumps({'receipts': [{'gasUsed': '0x1', 'logs': []}]}), encoding='utf-8')
            receipts = load_receipts(path)
        self.assertEqual(len(receipts), 1)
        self.assertEqual(receipts[0].gas_used, 1)

    def test_reports_bad_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'bad.json'
            path.write_text('{', encoding='utf-8')
            with self.assertRaises(ReceiptError):
                load_receipts(path)


if __name__ == '__main__':
    unittest.main()
