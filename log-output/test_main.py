import subprocess
import sys
import unittest
from datetime import datetime
from pathlib import Path
from uuid import UUID


class LogOutputTest(unittest.TestCase):
    def test_identifier_and_interval(self):
        script = Path(__file__).with_name('main.py')
        process = subprocess.Popen([sys.executable, '-u', str(script)], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        try:
            output, _ = process.communicate(timeout=11)
        except subprocess.TimeoutExpired:
            process.kill()
            output, _ = process.communicate()
        lines = output.strip().splitlines()
        self.assertGreaterEqual(len(lines), 2)
        records = [line.split(': ', 1) for line in lines]
        identifiers = [record[1] for record in records]
        UUID(identifiers[0])
        self.assertEqual(len(set(identifiers)), 1)
        timestamps = [datetime.fromisoformat(record[0]) for record in records]
        for previous, current in zip(timestamps, timestamps[1:]):
            self.assertAlmostEqual((current - previous).total_seconds(), 5, delta=1)


if __name__ == '__main__':
    unittest.main()
