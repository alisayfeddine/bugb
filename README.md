# c1work

Deterministic task/account attestation for a `c1work` task in an Opire bounty
workflow, plus the CLI that prints it. Standard library only.

The point is reproducibility: the same pair always produces the same digest, so a
digest can be pasted in a comment, compared later, and it either matches or it
does not. Nothing here reads the clock, the network or the environment.

## Install

No dependencies, no packaging step:

```bash
git clone https://github.com/rodrigompy/bugb && cd bugb
python -m unittest discover -s tests -v     # 18 tests
```

Python 3.10+ (the package uses `X | Y` annotations and `casefold`).

## Use

```bash
$ python -m c1work --json
{"account": "p account", "digest_sha256": "4b640c…4031", "status": "completed", "task_id": "c1work"}

$ python -m c1work --account "  P   account "
c1work (P account): completed [4b640c1da6ae]
```

### Verify a digest instead of trusting it

`--expect` compares against a known digest and sets the exit code, so it works as
a gate:

```bash
$ python -m c1work --expect 4b640c1da6ae0e6ced288161bf24293dd9a4dacf583a6fe215a019618cff4031
c1work (p account): completed [4b640c1da6ae]
ok: digest matches --expect          # stderr
$ echo $?
0
```

A wrong digest prints `mismatch: digest does not match --expect` and exits `1`.

### Batch

`--account` repeats; `--many` keeps every value instead of the last:

```bash
$ python -m c1work --many --account alice --account bob
c1work (alice): completed [b4607320e24d]
c1work (bob): completed [a550bc9bbf6f]
```

`--json` prints one JSON object per line, so the output stays pipeable.

## Exit codes

| code | meaning |
| --- | --- |
| `0` | success, and a matching `--expect` if one was given |
| `1` | `--expect` did not match |
| `2` | unusable input (empty or over-long field, bad command line) |

## What normalisation does, and why

Accounts arrive from a human, so cosmetic noise is folded before hashing:
surrounding and repeated whitespace collapses to one space, and characters
outside `A-Za-z0-9 ._@/-` become spaces (so `p$(id) account` and `p account` are
the same pair). Case is preserved in the output and folded for the digest, so
`P Account` and `p account` do not become two accounts. A field longer than 128
characters is rejected rather than silently truncated.

## Digest construction

`sha256("c1work/v1" | len(task) ":" task | len(account) ":" account)`, both fields
case-folded.

- The domain tag keeps this hash from colliding with any other SHA-256 of the same
  words.
- The length prefixes stop a boundary shift: `("ab", "c")` and `("a", "bc")` hash
  differently.
- Changing either field, or the domain tag, changes the digest; `test_domain_separation`
  pins the exact value so an accidental format change fails the suite.

This is an integrity check, not a signature: anyone can recompute it. It says the
pair is the pair, not that a particular person produced it.

## Layout

```
c1work/__init__.py   exports
c1work/core.py       normalize, digest, run_task, verify
c1work/cli.py        argument parsing, exit codes
c1work/__main__.py   python -m c1work
tests/test_c1work.py 18 tests, no network
```
