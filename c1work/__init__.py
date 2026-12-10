"""c1work — deterministic task/account attestation for an Opire bounty workflow."""

from .core import (
    InvalidArgument,
    TaskResult,
    digest,
    fold,
    normalize,
    run_task,
    verify,
)

__all__ = [
    "InvalidArgument",
    "TaskResult",
    "digest",
    "fold",
    "normalize",
    "run_task",
    "verify",
]

__version__ = "1.0.0"
