"""Generate bounded local traffic; errors/latency are intentionally injected."""
import argparse
import random
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from urllib.error import HTTPError, URLError
from urllib.request import urlopen

ROUTES = ("catalog", "orders", "accounts")


def run(seconds, rate, mode, seed):
    if not 1 <= seconds <= 900 or not 1 <= rate <= 20:
        raise ValueError("seconds must be 1–900 and rate 1–20")
    rng = random.Random(seed)
    counts = Counter()
    def request(route, scenario):
        try:
            with urlopen(f"http://127.0.0.1:8000/api/{route}?scenario={scenario}", timeout=5) as response:
                return response.status
        except HTTPError as error:
            return error.code
        except (URLError, TimeoutError):
            return "connection_error"

    started = time.monotonic()
    with ThreadPoolExecutor(max_workers=24) as pool:
        futures = []
        for n in range(seconds * rate):
            route = rng.choice(ROUTES)
            scenario = "normal"
            if route == "orders" and mode != "normal" and rng.random() < 0.65:
                scenario = mode
            futures.append(pool.submit(request, route, scenario))
            time.sleep(max(0, started + (n + 1) / rate - time.monotonic()))
        counts.update(future.result() for future in futures)
    return counts


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seconds", type=int, default=60)
    parser.add_argument("--rate", type=int, default=8, help="requests per second, max 20")
    parser.add_argument("--mode", choices=["normal", "slow", "error"], default="normal")
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    if not (1 <= args.seconds <= 900 and 1 <= args.rate <= 20):
        parser.error("seconds must be 1–900 and rate 1–20")
    result = run(args.seconds, args.rate, args.mode, args.seed)
    print(dict(result))
    raise SystemExit(1 if result.get("connection_error", 0) else 0)
