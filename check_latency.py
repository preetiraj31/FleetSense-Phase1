"""Measure p95 response time: python check_latency.py https://your-app-url"""

import sys
import time

import httpx


def p95(get):
    times = []
    for i in range(100):
        began = time.perf_counter()
        get(i).raise_for_status()
        times.append((time.perf_counter() - began) * 1000)
    return sorted(times)[94]


def main():
    base = sys.argv[1].rstrip("/")

    def forecast(i):
        return f"{base}/forecast?zone_id={[132, 138, 161][i % 3]}"

    httpx.get(f"{base}/health", timeout=120).raise_for_status()  # wake the server
    with httpx.Client(timeout=60) as client:
        client.get(f"{base}/health")
        results = {
            "forecast, new connection each time": p95(
                lambda i: httpx.get(forecast(i), timeout=60)),
            "forecast, reused connection": p95(lambda i: client.get(forecast(i))),
            "health only, reused connection": p95(lambda i: client.get(f"{base}/health")),
        }
    for name, value in results.items():
        print(f"p95 {name}: {value:.0f} ms")


if __name__ == "__main__":
    main()