"""Log output writer: writes a timestamped status line into a shared file."""
import os
from datetime import datetime, timezone
from pathlib import Path
from time import sleep
from uuid import uuid4

LOG_FILE = Path(os.environ.get('LOG_FILE', '/shared/log.txt'))
INTERVAL_SECONDS = float(os.environ.get('LOG_INTERVAL_SECONDS', '5'))

identifier = str(uuid4())


def timestamp():
    return datetime.now(timezone.utc).isoformat(timespec='milliseconds').replace('+00:00', 'Z')


def status_line():
    return f'{timestamp()}: {identifier}'


def append_line(line, log_file=LOG_FILE):
    log_file.parent.mkdir(parents=True, exist_ok=True)
    with log_file.open('a', encoding='utf-8') as handle:
        handle.write(line + '\n')


def main():
    while True:
        line = status_line()
        append_line(line)
        print(line, flush=True)
        sleep(INTERVAL_SECONDS)


if __name__ == '__main__':
    main()
