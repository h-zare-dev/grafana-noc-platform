import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from email.message import Message
from scripts import discovery as d


class Refresh(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / 'targets.json'
        self.key = self.path.with_name('key')
        self.key.write_text('a' * 36)
        self.key.chmod(0o600)
        self.row = dict(targets=['[2001:db8::1]:9100'], labels=dict.fromkeys(d.FIELDS, 'lab'))

    def test_bad_rows(self):
        for rows in ([], [self.row] * 2, [dict(self.row, targets=['bad:0'])],
                     [dict(self.row, labels=dict(self.row['labels'], secret='oops'))]):
            with self.assertRaises(ValueError):
                d.validate(rows)

    @patch.object(d, 'connect')
    def test_outage_and_refresh(self, connect):
        reply = connect.return_value.getresponse.return_value
        reply.status = 200
        reply.headers = Message()
        reply.headers['Content-Type'] = 'application/json'
        reply.headers['X-Snapshot-Unix'] = str(int(d.time.time()))
        def run(rows):
            reply.read.return_value = json.dumps(rows).encode()
            return d.sync('https://noc.invalid', self.key, self.path, metrics=self.path.with_suffix('.prom'))
        self.assertEqual(run([self.row]), 1)
        old = self.path.read_bytes()
        new = dict(self.row, targets=['lab.invalid:9200'], labels=dict(self.row['labels'], instance='new'))
        self.assertEqual(run([new]), 1)
        self.assertEqual(self.path.with_suffix('.json.previous').read_bytes(), old)
        extra = dict(self.row, labels=dict(self.row['labels'], server_id='other'))
        self.assertEqual(run([new, extra]), 2)
        self.assertEqual(run([new]), 1)
        good = self.path.read_bytes()
        with self.assertRaises(ValueError):
            run([])
        reply.headers.replace_header('X-Snapshot-Unix', '1')
        with self.assertRaises(ValueError):
            run([self.row])
        connect.side_effect = d.ssl.SSLError()
        with self.assertRaises(OSError):
            run([self.row])
        self.assertEqual(self.path.read_bytes(), good)

    def test_dashboard_legends_identify_the_right_series(self):
        dashboard = Path(__file__).resolve().parents[1] / 'dashboards' / 'discovery.json'
        targets = {p['id']: p['targets'][0] for p in json.loads(dashboard.read_text())['panels']}
        # The age is per collector. The expected series identifies the missing
        # server by ID, even when Prometheus adds a collector instance label.
        self.assertIn('noc_discovery_timestamp_seconds', targets[2]['expr'])
        self.assertEqual(targets[2]['legendFormat'], '{{instance}}')
        self.assertIn('noc_discovery_expected', targets[3]['expr'])
        self.assertEqual(targets[3]['legendFormat'], '{{server_id}}')
