"""Monotonic local diagnostic spans; never authority, clock overrides or retries."""
from contextlib import contextmanager
import time

@contextmanager
def span(events,phase):
    event={'phase':phase,'startedMonotonicNs':time.monotonic_ns(),'completed':False}
    events.append(event)
    try:
        yield
        event['completed']=True
    finally:
        event['finishedMonotonicNs']=time.monotonic_ns()
        event['durationMs']=(event['finishedMonotonicNs']-event['startedMonotonicNs'])/1000000
