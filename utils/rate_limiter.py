import threading
import time
from abc import ABC, abstractmethod


class BaseRateLimiter(ABC):
    """
    every rate limiter class doesn't have to be thread-safe,
    since the rate-limiter-executor will ensure to run each rate-limiter in a single thread.
    """

    @abstractmethod
    def acquire(self) -> None:
        """
        acquire a place in this rate-limiter.
        """
        pass

    @abstractmethod
    def release(self) -> None:
        """
        meaning the request is over.
        can be useful when handling request max concurrent.
        """
        pass

    @abstractmethod
    def test(self) -> bool:
        """
        test if the rate-limiter is available.
        """
        pass


class ConcurrentRateLimiter(BaseRateLimiter):
    def __init__(self, max_concurrent: int):
        self.max_concurrent = max_concurrent
        self.remain = max_concurrent

    def acquire(self) -> None:
        if self.remain > 0:
            self.remain -= 1
        else:
            raise RuntimeError("[ConcurrentRateLimiter] max concurrent reached.")

    def release(self) -> None:
        self.remain += 1
        if self.remain > self.max_concurrent:
            self.remain = self.max_concurrent

    def test(self) -> bool:
        return self.remain > 0


class QPSRateLimiter(BaseRateLimiter):
    def __init__(self, window: int, max_requests: int):
        """
        :param window: the time window in milliseconds.
        :param max_requests: the max requests in the time window.
        """
        self.window = window
        self.max_requests = max_requests

        self.time_window = []

    def __remove_expired(self) -> None:
        current = time.time() * 1000
        oldest = current - self.window
        while self.time_window and self.time_window[0] < oldest:
            self.time_window.pop(0)

    def acquire(self) -> None:
        self.__remove_expired()
        current = time.time() * 1000
        if len(self.time_window) < self.max_requests:
            self.time_window.append(current)
        else:
            raise RuntimeError("[QPSRateLimiter] max requests reached.")

    def release(self) -> None:
        pass

    def test(self) -> bool:
        self.__remove_expired()
        return len(self.time_window) < self.max_requests


###################################BASE_RATE_LIMITER_EXECUTOR###################################
class RateLimiterExecutor(ABC):
    def __init__(self, rate_limiters: list[BaseRateLimiter]):
        self.rate_limiters = rate_limiters
        self.lock = threading.Lock()
        self.available = threading.Condition(self.lock)

        # this must be added because:
        # due to the rate-limiter like QPSRateLimiter,
        # the availability can change not just because return of certain llm,
        # but also as the time pass by
        self.__start_active_notify_thread()

    def __test_all(self) -> bool:
        return all(rate_limiter.test() for rate_limiter in self.rate_limiters)

    def __acquire_all(self) -> None:
        for rate_limiter in self.rate_limiters:
            rate_limiter.acquire()

    def __release_all(self) -> None:
        for rate_limiter in self.rate_limiters:
            rate_limiter.release()

    def __start_active_notify_thread(self):
        def active_notify_thread():
            while True:
                with self.lock:
                    if self.__test_all():
                        self.available.notify(1)
                time.sleep(0.2)

        notify_thread = threading.Thread(target=active_notify_thread, daemon=True)
        notify_thread.start()

    def acquire(self):
        with self.lock:
            while not self.__test_all():
                self.available.wait()
            self.__acquire_all()

    def release(self):
        with self.lock:
            self.__release_all()
