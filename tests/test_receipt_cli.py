import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from receipt_cli import main, render_json, render_table
from receipt_parser import Receipt


class RenderTests(unittest.TestCase):
    def test_table_has_headers(self):
        text = render_table([Receipt('0xabc', 1, 'success', 21000, 2)])
        self.assertIn('transaction', text)
        self.assertIn('21000', text)
        self.assertIn('2', text)

    def test_json_shape(self):
        payload = json.loads(render_json([Receipt('0xabc', 1, 'failed', 5, 0)]))
        self.assertEqual(payload[0]['status'], 'failed')
        self.assertEqual(payload[0]['log_count'], 0)


class MainTests(unittest.TestCase):
    def _write(self, directory: str, receipts: list[dict]) -> Path:
        path = Path(directory) / 'receipts.json'
        path.write_text(json.dumps(receipts), encoding='utf-8')
        return path

    def test_failed_only_filters(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = self._write(tmp, [
                {'transactionHash': '0x1', 'status': '0x1', 'gasUsed': '0x1', 'logs': []},
                {'transactionHash': '0x2', 'status': '0x0', 'gasUsed': '0x2', 'logs': [{}]},
            ])
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                code = main([str(path), '--failed-only'])
        self.assertEqual(code, 0)
        self.assertIn('0x2', out.getvalue())
        self.assertNotIn('0x1', out.getvalue())

    def test_missing_file_returns_one(self):
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            code = main(['does-not-exist.json'])
        self.assertEqual(code, 1)
        self.assertIn('cannot read', err.getvalue())


if __name__ == '__main__':
    unittest.main()
