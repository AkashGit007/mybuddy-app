from app.ratelimit import WINDOW_SECONDS, FailureLimiter


def test_login_locks_after_five_failures(client, register):
    register()
    good = {"email": "ada@example.com", "password": "correct-horse-1"}
    bad = {**good, "password": "wrong-password-1"}
    for _ in range(5):
        assert client.post("/auth/login", json=bad).status_code == 401
    assert client.post("/auth/login", json=good).status_code == 429


def test_lock_expires():
    now = [0.0]
    limiter = FailureLimiter(clock=lambda: now[0])
    for _ in range(5):
        limiter.fail("k")
    assert limiter.blocked("k")
    now[0] = WINDOW_SECONDS + 1
    assert not limiter.blocked("k")
