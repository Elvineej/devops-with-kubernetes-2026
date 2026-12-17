from datetime import datetime, timezone
from time import sleep
from uuid import uuid4


def main():
    identifier = str(uuid4())
    while True:
        timestamp = datetime.now(timezone.utc).isoformat(timespec='milliseconds').replace('+00:00', 'Z')
        print(f'{timestamp}: {identifier}', flush=True)
        sleep(5)


if __name__ == '__main__':
    main()
