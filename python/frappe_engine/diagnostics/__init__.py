"""Headless diagnostic contracts, fact providers, rules, and validation service.

This package marker intentionally performs zero eager imports so leaf modules
(``spans.py``, ``models.py``) can be imported without loading rules, storage,
or transport adapters.
"""
