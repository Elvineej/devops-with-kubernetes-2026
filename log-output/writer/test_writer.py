import subprocess
import sys
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from time import sleep
from uuid import UUID

import main


class WriterTest(unittest.TestCase):
    def test_status_line_format(self):
        timestamp, value = main.status_line().split(': ', 1)
        datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
        UUID(value)

    def test_identifier_is_stable(self):
        first = main.status_line().split(': ', 1)[1]
        second = main.status_line().split(': ', 1)[1]
        self.assertEqual(first, second)

    def test_append_creates_missing_directories(self):
        with tempfile.TemporaryDirectory() as directory:
            log_file = Path(directory) / 'nested' / 'log.txt'
            main.append_line('first', log_file)
            main.append_line('second', log_file)
            self.assertEqual(log_file.read_text(encoding='utf-8').splitlines(), ['first', 'second'])


class WriterProcessTest(unittest.TestCase):
    def test_writes_every_interval(self):
        with tempfile.TemporaryDirectory() as directory:
            log_file = Path(directory) / 'log.txt'
            env = {'LOG_FILE': str(log_file), 'LOG_INTERVAL_SECONDS': '1', 'PATH': '/usr/bin:/bin'}
            process = subprocess.Popen(
                [sys.executable, '-u', str(Path(__file__).with_name('main.py'))],
                env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
            try:
                sleep(3.5)
            finally:
                process.terminate()
                process.wait(timeout=5)
                process.stdout.close()
            lines = [line for line in log_file.read_text(encoding='utf-8').splitlines() if line.strip()]
            self.assertGreaterEqual(len(lines), 3)
            identifiers = {line.split(': ', 1)[1] for line in lines}
            self.assertEqual(len(identifiers), 1)
            stamps = [datetime.fromisoformat(line.split(': ', 1)[0].replace('Z', '+00:00')) for line in lines]
            for previous, current in zip(stamps, stamps[1:]):
                self.assertAlmostEqual((current - previous).total_seconds(), 1, delta=0.5)


if __name__ == '__main__':
    unittest.main()
