# Copyright (c) Microsoft Corporation. All rights reserved.
# Licensed under the MIT License.
"""Pytest bootstrap ensuring ``python/`` and ``bundled/libs/`` are on ``sys.path``."""

from __future__ import annotations

import pathlib
import sys

_PYTHON_DIR = pathlib.Path(__file__).resolve().parent.parent
if str(_PYTHON_DIR) not in sys.path:
    sys.path.insert(0, str(_PYTHON_DIR))

from tests._helpers import ensure_python_paths

ensure_python_paths()
