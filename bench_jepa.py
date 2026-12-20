import asyncio, base64, time, statistics
import aiohttp

URL = "http://192.168.137.1:8190/v1/embed"
IMAGE_PATH = "docs/images/1.png"
TOTAL_REQUESTS = 100
CONCURRENCY = 4

with open(IMAGE_PATH, "rb") as f:
    b64_img = base64.b64encode(f.read()).decode("utf-8")

PAYLOAD = {"image_b64": b64_img, "mime": "image/png"}

async def worker(session, sem, latencies):
    async with sem:
        t0 = time.perf_counter()
        async with session.post(URL, json=PAYLOAD) as resp:
            await resp.read()
            resp.raise_for_status()
        latencies.append((time.perf_counter() - t0) * 1000)

async def main():
    sem = asyncio.Semaphore(CONCURRENCY)
    latencies = []
    async with aiohttp.ClientSession() as session:
        for _ in range(3):
            await worker(session, sem, [])
        t_start = time.perf_counter()
        await asyncio.gather(*(worker(session, sem, latencies) for _ in range(TOTAL_REQUESTS)))
        elapsed = time.perf_counter() - t_start

    latencies.sort()
    p50 = statistics.median(latencies)
    p95 = latencies[int(0.95 * len(latencies)) - 1]
    p99 = latencies[int(0.99 * len(latencies)) - 1]
    print(f"FPS: {TOTAL_REQUESTS / elapsed:.2f} | p50: {p50:.1f}ms | p95: {p95:.1f}ms | p99: {p99:.1f}ms")

asyncio.run(main())
