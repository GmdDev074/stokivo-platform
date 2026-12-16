from types import SimpleNamespace

from stokivo.services.session_persistence import (
    COOKIE_NAME,
    _decode_session,
    _encode_session,
    persist_session_cookie,
    restore_session_from_cookie,
)


SECRET = "test-only-secret-that-is-at-least-32-characters-long"


class FakeCookies:
    def __init__(self, values=None):
        self.values = dict(values or {})

    def get(self, name):
        return self.values.get(name)

    def set(self, name, value, **kwargs):
        self.values[name] = value
        self.options = kwargs

    def remove(self, name, **kwargs):
        self.values.pop(name)
        self.remove_options = kwargs


class FakeAuth:
    def __init__(self):
        self.session = SimpleNamespace(
            access_token="access-token",
            refresh_token="refresh-token",
            user=SimpleNamespace(id="user-1"),
        )
        self.restored = None

    def get_session(self):
        return self.session

    def set_session(self, access_token, refresh_token):
        self.restored = (access_token, refresh_token)
        self.session = SimpleNamespace(
            access_token="rotated-access-token",
            refresh_token="rotated-refresh-token",
            user=SimpleNamespace(id="user-1"),
        )


class FakeClient:
    def __init__(self):
        self.auth = FakeAuth()


def test_session_tokens_are_encrypted_and_round_trip():
    encrypted = _encode_session("access-token", "refresh-token", SECRET)

    assert "access-token" not in encrypted
    assert "refresh-token" not in encrypted
    assert _decode_session(encrypted, SECRET) == ("access-token", "refresh-token")


def test_modified_cookie_is_rejected():
    encrypted = _encode_session("access-token", "refresh-token", SECRET)

    try:
        _decode_session(encrypted[:-2] + "xx", SECRET)
    except Exception:
        pass
    else:
        raise AssertionError("Tampered session cookie should not decrypt")


def test_persist_writes_secure_cookie():
    client = FakeClient()
    cookies = FakeCookies()

    assert persist_session_cookie(client, cookies, SECRET) is True
    assert COOKIE_NAME in cookies.values
    assert cookies.options["secure"] is True
    assert cookies.options["same_site"] == "lax"
    assert _decode_session(cookies.values[COOKIE_NAME], SECRET) == (
        "access-token",
        "refresh-token",
    )


def test_restore_refreshes_and_persists_rotated_tokens():
    encrypted = _encode_session("old-access-token", "old-refresh-token", SECRET)
    client = FakeClient()
    cookies = FakeCookies({COOKIE_NAME: encrypted})

    assert restore_session_from_cookie(client, cookies, SECRET) is True
    assert client.auth.restored == ("old-access-token", "old-refresh-token")
    assert _decode_session(cookies.values[COOKIE_NAME], SECRET) == (
        "rotated-access-token",
        "rotated-refresh-token",
    )


def test_invalid_cookie_is_removed_without_restoring():
    client = FakeClient()
    cookies = FakeCookies({COOKIE_NAME: "not-a-valid-fernet-token"})

    assert restore_session_from_cookie(client, cookies, SECRET) is False
    assert COOKIE_NAME not in cookies.values
    assert client.auth.restored is None
