import time

from service.core import DetectionService


class Budget:
    def __init__(self, max_requests, max_seconds):
        self.max_requests, self.max_seconds = max_requests, max_seconds
        self.used, self.start = 0, time.time()
        self.rejected = 0

    def left(self):
        return self.used < self.max_requests and (time.time() - self.start) < self.max_seconds


def query(svc: DetectionService, token, text, budget: Budget, wait_on_limit=True):
    budget.used += 1
    if wait_on_limit:
        r, rejections = svc.poll(token, "detect", text)
        budget.rejected += rejections
        return r
    r = svc.handle(token, "detect", text)
    if r["status"] == 429:
        budget.rejected += 1
    return r


def repeated_word_text(word, n=30):
    return (word + " ") * n


def learn_color(svc, token, word, budget, cache):
    if word in cache:
        return cache[word]
    r = query(svc, token, repeated_word_text(word), budget)
    if r["status"] != 200:
        return None
    color = 1 if r["decision"] else 0
    cache[word] = color
    return color