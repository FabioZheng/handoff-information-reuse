"""Which main run the later stages build on.

Every later stage (second reader, repeated handoff, allocation judge, analyses)
finds the main run under the first 12 characters of its protocol hash: a hash of
the config and of the protocol source files (``run_exp5_capped.PROTOCOL_CODE``).

The reported main run is stored as ``b58e4132a923``. The protocol files have been
reorganised twice since, without changing what a run does: first the shared
modules and data folders were renamed, then the few helpers the study imported
from earlier experiments were moved into its own modules. Each step changed the
hash, so ``STORED`` maps the hash of exactly this code and the frozen config to
the stored run. Any further edit to a protocol file or to the frozen config
gives a hash that is not listed here, and the later stages then refuse the
stored run. ``tests/selftest_exp5_capped.py`` fails when that happens.

A checkout that does not hold the stored run has nothing to continue: its own
main run is written under the current hash, and the later stages read that one.
"""
import run_exp5_capped as rc

STORED = {  # hash of this code and the frozen config -> hash in the stored run's manifest
    "1ec439263925e3595a99f74fbd8af6b78c3e07d0bd8f9dbac321646d6c015240":
        "b58e4132a923d6950a6c150ee8a119a7f848797a2b456a1b7f7871e315757bab",
}


def parent_signature(cfg: dict) -> str:
    """Protocol hash of the main run these code and config continue."""
    signature = rc.protocol_hash(cfg)
    stored = STORED.get(signature)
    if stored and any((rc.ROOT / cfg["run_root"]).glob(f"*/{stored[:12]}/manifest.json")):
        return stored
    return signature
