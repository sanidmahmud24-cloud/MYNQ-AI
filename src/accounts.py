"""Our own accounts: create an account, sign in with a username and a password.

Safety rules used here:
  - Passwords are never stored. We keep a salted scrypt hash (a slow, one-way scramble) per user.
  - Wrong passwords are counted; after MAX_FAILED_LOGINS in a row the account is locked for LOCK_MINUTES.
  - The same message is shown for "no such user" and "wrong password", so nobody can find out which names exist.
  - If SIGNUP_CODE is set, only people who know the code can create an account.

Accounts live in the Astra DB collection config.USERS_COLLECTION (the same on every computer).
There is no e-mail check (no mail service), so a name and password prove nothing about who someone is -
use SIGNUP_CODE to keep strangers out.
"""

import hashlib
import hmac
import re
import secrets
import time

from astrapy import DataAPIClient

from src import config

USERNAME_RE = re.compile(r"^[a-z0-9._-]{3,30}$")
MIN_PASSWORD = 8
BAD_LOGIN = "Wrong username or password."

_collection = None


class _Users:
    """The accounts collection in Astra DB. Right after the collection is created for the very first time
    the database can answer with an error for a moment, so every call is tried a few times."""

    def __init__(self, collection):
        self._c = collection

    def _retry(self, fn, *args, **kwargs):
        last = None
        for attempt in range(4):
            try:
                return fn(*args, **kwargs)
            except Exception as err:  # transient while the new collection becomes ready
                last = err
                time.sleep(1.5 * (attempt + 1))
        raise last

    def find_one(self, *a, **k):
        return self._retry(self._c.find_one, *a, **k)

    def insert_one(self, *a, **k):
        return self._retry(self._c.insert_one, *a, **k)

    def update_one(self, *a, **k):
        return self._retry(self._c.update_one, *a, **k)


def _users() -> _Users:
    """The Astra DB collection that holds the accounts (created on first use)."""
    global _collection
    if _collection is None:
        db = DataAPIClient().get_database_by_api_endpoint(
            config.ASTRA_DB_API_ENDPOINT, token=config.ASTRA_DB_APPLICATION_TOKEN
        )
        try:
            if config.USERS_COLLECTION not in db.list_collection_names():
                db.create_collection(config.USERS_COLLECTION)
        except Exception:
            pass  # someone else (another click) created it at the same moment - that is fine
        _collection = _Users(db.get_collection(config.USERS_COLLECTION))
    return _collection


def user_key(username: str) -> str:
    """A short, stable id for a username (names this user's chat file and tags their documents)."""
    return hashlib.sha256(("u:" + username.strip().lower()).encode("utf-8")).hexdigest()[:16]


def hash_password(password: str, salt: bytes | None = None) -> tuple[str, str]:
    """Return (salt_hex, hash_hex). scrypt is slow on purpose, so guessing passwords is expensive."""
    salt = salt or secrets.token_bytes(16)
    digest = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=2**14, r=8, p=1, dklen=32)
    return salt.hex(), digest.hex()


def check_password(password: str, salt_hex: str, hash_hex: str) -> bool:
    _, candidate = hash_password(password, bytes.fromhex(salt_hex))
    return hmac.compare_digest(candidate, hash_hex)


def register(username: str, name: str, password: str, code: str = "") -> tuple[bool, str]:
    """Create an account. Returns (ok, message)."""
    username = username.strip().lower()
    name = name.strip() or username
    if config.SIGNUP_CODE and not hmac.compare_digest(code.strip(), config.SIGNUP_CODE):
        return False, "The invitation code is not correct."
    if not USERNAME_RE.match(username):
        return False, "Username: 3 to 30 characters, only letters, numbers, dot, dash or underscore."
    if len(password) < MIN_PASSWORD:
        return False, f"Password must be at least {MIN_PASSWORD} characters."
    if password.lower() == username:
        return False, "Password must be different from the username."
    key = user_key(username)
    if _users().find_one({"_id": key}):
        return False, "That username is already taken."
    salt, digest = hash_password(password)
    _users().insert_one(
        {"_id": key, "username": username, "name": name[:60], "salt": salt, "hash": digest,
         "created": int(time.time()), "fails": 0, "locked_until": 0}
    )
    return True, "Account created. You can sign in now."


def change_password(username: str, old_password: str, new_password: str) -> tuple[bool, str]:
    """Change the password of a signed-in person. The current password must be right (it counts like a
    sign-in attempt, so guessing it through this form also gets the account locked)."""
    user, message = login(username, old_password)
    if user is None:
        return False, "The current password is not correct." if message == BAD_LOGIN else message
    if len(new_password) < MIN_PASSWORD:
        return False, f"The new password must be at least {MIN_PASSWORD} characters."
    if new_password.lower() == username.strip().lower():
        return False, "The new password must be different from the username."
    if new_password == old_password:
        return False, "The new password must be different from the current one."
    salt, digest = hash_password(new_password)
    _users().update_one({"_id": user_key(username)}, {"$set": {"salt": salt, "hash": digest, "fails": 0, "locked_until": 0}})
    return True, "Password changed."


def login(username: str, password: str) -> tuple[dict | None, str]:
    """Check a username and password. Returns (user, message); user is None when it failed."""
    username = username.strip().lower()
    doc = _users().find_one({"_id": user_key(username)}) if username else None
    if not doc:
        hash_password(password)  # spend the same time as a real check, so timing does not reveal the name
        return None, BAD_LOGIN
    now = int(time.time())
    if doc.get("locked_until", 0) > now:
        minutes = (doc["locked_until"] - now) // 60 + 1
        return None, f"Too many wrong passwords. Try again in about {minutes} minute(s)."
    if check_password(password, doc["salt"], doc["hash"]):
        if doc.get("fails"):
            _users().update_one({"_id": doc["_id"]}, {"$set": {"fails": 0, "locked_until": 0}})
        return {"username": doc["username"], "name": doc.get("name") or doc["username"], "key": doc["_id"]}, ""
    fails = int(doc.get("fails", 0)) + 1
    update = {"fails": fails}
    if fails >= config.MAX_FAILED_LOGINS:
        update = {"fails": 0, "locked_until": now + config.LOCK_MINUTES * 60}
    _users().update_one({"_id": doc["_id"]}, {"$set": update})
    return None, BAD_LOGIN
