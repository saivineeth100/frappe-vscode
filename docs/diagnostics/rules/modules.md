# Module registration diagnostic rules

[Diagnostics overview](../README.md)

## FR-MOD-001

**Module not listed in `modules.txt`** · Default: **Warning** (On)

Flags DocType and Report JSON definitions whose literal `module` value is not listed in the owning app's canonical `<app>/modules.txt`.

When `<app>/modules.txt` is absent or the source index coverage is incomplete, the rule abstains (`unavailable`) rather than guessing.
