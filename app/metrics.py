"""Thread-safe, bounded-cardinality Prometheus text exposition."""
from collections import defaultdict
from threading import Lock

BUCKETS = (0.01, 0.05, 0.1, 0.25, 0.5, 1, 2, 5)


class Metrics:
    def __init__(self):
        self.lock = Lock()
        self.counts = defaultdict(int)
        self.sums = defaultdict(float)
        self.buckets = defaultdict(int)

    def observe(self, route: str, status: int, duration: float):
        with self.lock:
            key = (route, str(status))
            self.counts[key] += 1
            self.sums[key] += duration
            for boundary in BUCKETS:
                if duration <= boundary:
                    self.buckets[(key, boundary)] += 1

    def render(self) -> str:
        with self.lock:
            lines = [
                "# HELP lab_http_requests_total Completed simulated API requests.",
                "# TYPE lab_http_requests_total counter",
            ]
            for (route, status), count in sorted(self.counts.items()):
                lines.append(f'lab_http_requests_total{{route="{route}",status="{status}"}} {count}')
            lines.extend([
                "# HELP lab_http_request_duration_seconds Simulated API request duration.",
                "# TYPE lab_http_request_duration_seconds histogram",
            ])
            for key, count in sorted(self.counts.items()):
                route, status = key
                labels = f'route="{route}",status="{status}"'
                for boundary in BUCKETS:
                    lines.append(f'lab_http_request_duration_seconds_bucket{{{labels},le="{boundary}"}} {self.buckets[(key, boundary)]}')
                lines.append(f'lab_http_request_duration_seconds_bucket{{{labels},le="+Inf"}} {count}')
                lines.append(f'lab_http_request_duration_seconds_count{{{labels}}} {count}')
                lines.append(f'lab_http_request_duration_seconds_sum{{{labels}}} {self.sums[key]:.9f}')
            return "\n".join(lines) + "\n"
