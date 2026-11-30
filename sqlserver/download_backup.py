"""Download the official AdventureWorks backup in bounded, retryable ranges."""
import hashlib
from concurrent.futures import ThreadPoolExecutor, as_completed
import time
import urllib.request
from pathlib import Path

URL = 'https://github.com/microsoft/sql-server-samples/releases/download/adventureworks/AdventureWorks2014.bak'
destination = Path('/tmp/AdventureWorks2014.bak')
with urllib.request.urlopen(urllib.request.Request(URL + '?download=1', method='HEAD'), timeout=30) as head:
    asset_url = head.url
    total = int(head.headers['Content-Length'])
chunk_size = 256 * 1024

def download_range(start):
    end = min(start + chunk_size, total) - 1
    for attempt in range(3):
        try:
            request = urllib.request.Request(asset_url + f'&part={start}&attempt={attempt}', headers={'Range': f'bytes={start}-{end}'})
            started = time.monotonic()
            with urllib.request.urlopen(request, timeout=20) as response:
                if response.status != 206 or not response.headers.get('Content-Range', '').startswith(f'bytes {start}-{end}/'):
                    raise RuntimeError('Server did not honor the requested backup range')
                data = bytearray()
                while piece := response.read1(65536):
                    data.extend(piece)
                    if time.monotonic() - started > 40:
                        raise TimeoutError('Backup range exceeded 40 seconds')
            if len(data) != end - start + 1:
                raise RuntimeError('Incomplete backup range')
            return start, data
        except Exception as error:
            print(f'Range {start}-{end}, attempt {attempt + 1}: {error}', flush=True)
            if attempt == 2:
                raise
            time.sleep(2)

with destination.open('wb') as output, ThreadPoolExecutor(max_workers=6) as pool:
    output.truncate(total)
    futures = [pool.submit(download_range, start) for start in range(0, total, chunk_size)]
    downloaded = 0
    for future in as_completed(futures):
        start, data = future.result()
        output.seek(start)
        output.write(data)
        downloaded += len(data)
        print(f'Downloaded {downloaded}/{total} bytes', flush=True)
if destination.stat().st_size != total:
    raise RuntimeError('Backup length mismatch')
with destination.open('rb') as backup:
    print('Backup SHA256:', hashlib.file_digest(backup, 'sha256').hexdigest())
