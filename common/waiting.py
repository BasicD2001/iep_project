import time


def retry_until_ready(factory, attempts=60, delay_seconds=2, exceptions=(Exception,)):
    """Calls `factory()` until it succeeds, retrying on the given exceptions.

    Containers in this system are started together by docker-compose/Kubernetes
    with no strict ordering guarantee, so every service waits out its
    datastore's startup instead of crashing on the first connection attempt.
    A fresh MySQL/Mongo first-time initialization can itself take well over a
    minute, so the default budget (120s) comfortably covers a cold start.
    """
    last_error = None
    for attempt in range(1, attempts + 1):
        try:
            return factory()
        except exceptions as error:
            last_error = error
            if attempt == attempts:
                raise
            time.sleep(delay_seconds)
    raise last_error
