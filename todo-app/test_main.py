import os
import queue
import re
import subprocess
import sys
import threading
import unittest
from pathlib import Path
from urllib.request import urlopen


class ServerTest(unittest.TestCase):
    def test_startup_and_http(self):
        env = dict(os.environ, PORT='0')
        process = subprocess.Popen(
            [sys.executable, '-u', str(Path(__file__).with_name('main.py'))],
            env=env, stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT, text=True
        )
        try:
            output = queue.Queue()
            threading.Thread(target=lambda: output.put(process.stdout.readline()), daemon=True).start()
            line = output.get(timeout=10).strip()
            match = re.fullmatch(r'Server started in port (\d+)', line)
            self.assertIsNotNone(match, line)
            port = int(match.group(1))
            with urlopen(f'http://127.0.0.1:{port}/', timeout=5) as response:
                self.assertEqual(response.status, 200)
                self.assertEqual(response.read(), b'Todo application')
        finally:
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
            process.stdout.close()


if __name__ == '__main__':
    unittest.main()
