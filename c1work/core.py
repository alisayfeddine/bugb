"""The verification core. No I/O, no clock, no environment: every function here
returns the same value for the same input, which is what makes a digest usable as
an attestation.

Two properties matter and both are tested:

* ``normalize`` folds the cosmetic differences a human introduces when the same
  account is typed by hand (case, spacing, surrounding punctuation) so an account
  does not silently become two accounts.
* ``digest`` is domain-separated and length-prefixed, so a task id and an account
  cannot be shifted across the ``:`` boundary into a colliding pair.
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import asdict, dataclass

DOMAIN = "c1work/v1"

# Account labels are display strings, not paths: letters, digits, spaces and
# ``-_.@/`` cover handles, e-mail addresses and dotted ids without letting a
# newline or a shell metacharacter through.
_ALLOWED = re.compile(r"[^A-Za-z0-9 ._@/-]+")
_MAX_LEN = 128


class InvalidArgument(ValueError):
    """Raised when an account or task id cannot be normalised to something usable."""


def normalize(value: str, *, field: str, default: str | None = None) -> str:
    """Trim, collapse inner whitespace and reject what cannot be an identifier.

    Returns ``default`` normalised when ``value`` is empty and a default is given;
    raises ``InvalidArgument`` otherwise. The error names the field, because the
    CLI re-emits it verbatim.
    """
    if value is None:
        value = ""
    text = " ".join(str(value).split())
    text = _ALLOWED.sub(" ", text)
    text = " ".join(text.split())
    if not text:
        if default is None:
            raise InvalidArgument(f"{field} must not be empty")
        text = " ".join(default.split())
    if len(text) > _MAX_LEN:
        raise InvalidArgument(f"{field} is longer than {_MAX_LEN} characters")
    return text


def fold(value: str) -> str:
    """The caseless form used for hashing only.

    Display keeps the case the caller typed; the digest does not, so ``P Account``
    and ``p account`` are one account rather than two that look identical.
    """
    return value.casefold()


def digest(task_id: str, account: str) -> str:
    """SHA-256 over a domain tag and length-prefixed fields.

    ``len:`` prefixes mean the pair ("ab", "c") and ("a", "bc") hash differently,
    and the fixed domain tag keeps this digest from being confused with any other
    SHA-256 of the same words. Both fields are case-folded first.
    """
    task_b = fold(task_id).encode("utf-8")
    acct_b = fold(account).encode("utf-8")
    payload = b"%s|%d:%s|%d:%s" % (DOMAIN.encode(), len(task_b), task_b, len(acct_b), acct_b)
    return hashlib.sha256(payload).hexdigest()


@dataclass(frozen=True)
class TaskResult:
    task_id: str
    account: str
    status: str
    digest_sha256: str

    def as_dict(self) -> dict:
        return asdict(self)


def run_task(account: str = "p account", task_id: str = "c1work") -> TaskResult:
    """Normalise the pair and return a completed result with its digest."""
    acct = normalize(account, field="account", default="p account")
    task = normalize(task_id, field="task_id", default="c1work")
    return TaskResult(task, acct, "completed", digest(task, acct))


def verify(task_id: str, account: str, expected: str) -> bool:
    """True when ``expected`` is the digest of the normalised pair.

    Case-insensitive on the hex, because an attestation copied out of a chat window
    often arrives upper-cased.
    """
    if not expected:
        return False
    return digest(
        normalize(task_id, field="task_id", default="c1work"),
        normalize(account, field="account", default="p account"),
    ) == expected.strip().lower()
