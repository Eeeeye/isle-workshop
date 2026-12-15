import json
import os
import urllib.error
import urllib.request

ORIGIN = "http://127.0.0.1:" + str(int(os.getenv("ISLE_TEST_PORT", "8080")))
CLIENT = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def call(path, body=None, actor="designer", *, method=None, status=200, raw=False):
    assert path.startswith("/") and not path.startswith("//")
    req = urllib.request.Request(
        ORIGIN + path,
        data=None if body is None else json.dumps(body, ensure_ascii=False).encode(),
        headers={"X-Studio-Role": actor, "Content-Type": "application/json"},
        method=method,
    )
    try:
        with CLIENT.open(req, timeout=12) as response:
            data = response.read()
            code = response.status
    except urllib.error.HTTPError as exc:
        data = exc.read()
        code = exc.status
    if code != status:
        raise AssertionError(f"{path} returned {code}, expected {status} · {data[:175]!r}")
    return data if raw else json.loads(data)
