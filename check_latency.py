"""Measure p95 response time: python check_latency.py https://your-app-url"""

import sys
import time
from urllib.request import urlopen

base = sys.argv[1].rstrip("/")
urlopen(f"{base}/health", timeout=120).read()  # wake the server first
times = []
for i in range(100):
    zone = [132, 138, 161][i % 3]
    began = time.perf_counter()
    urlopen(f"{base}/forecast?zone_id={zone}", timeout=60).read()
    times.append((time.perf_counter() - began) * 1000)
print(f"p95: {sorted(times)[94]:.0f} ms over {len(times)} requests")
