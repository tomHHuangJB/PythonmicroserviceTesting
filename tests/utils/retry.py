import time


def request_with_retry(request_fn, retries=3, base_delay=1.0):
    """Retry a request function on transient failures.

    Retry conditions:
    - Exceptions from request_fn
    - Response status >= 500
    """
    last_response = None
    for attempt in range(retries):
        try:
            response = request_fn()
            last_response = response
            if response.status_code < 500:
                return response
        except Exception:
            if attempt == retries - 1:
                raise
        time.sleep(base_delay * (2 ** attempt))
    return last_response
