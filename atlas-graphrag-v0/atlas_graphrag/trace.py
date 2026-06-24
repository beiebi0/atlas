"""Lightweight instrumentation: per-step latency + LLM token count.

A stand-in for the production "granular tracing / cost-per-request" concern --
small now, but the seam is here from day one.
"""
import time
from contextlib import contextmanager


class Tracer:
    def __init__(self):
        self.rows = []
        self.meta = {}

    @contextmanager
    def step(self, name):
        t0 = time.perf_counter()
        try:
            yield
        finally:
            self.rows.append((name, (time.perf_counter() - t0) * 1000))

    def total_ms(self):
        return sum(ms for _, ms in self.rows)

    def report(self):
        print("\n- trace -")
        for name, ms in self.rows:
            print(f"  {name:<26} {ms:8.1f} ms")
        if self.meta:
            print(
                f"  generate backend: {self.meta.get('backend', '?')}"
                f"  (LLM tokens: {self.meta.get('tokens', 0)})"
            )
        print(f"  {'total':<26} {self.total_ms():8.1f} ms")
