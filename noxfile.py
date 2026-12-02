# Copyright (c) Microsoft Corporation. All rights reserved.
# Licensed under the MIT License.
"""All the action we need during build"""

import json
import os
import pathlib
import urllib.request as url_lib
from typing import List

import nox  # pylint: disable=import-error


def _install_bundle(session: nox.Session) -> None:
    session.install(
        "-t",
        "./bundled/libs",
        "--no-cache-dir",
        "--implementation",
        "py",
        "--no-deps",
        "--upgrade",
        "-r",
        "./python/requirements.txt",
    )


def _check_files(names: List[str]) -> None:
    root_dir = pathlib.Path(__file__).parent
    for name in names:
        file_path = root_dir / name
        lines: List[str] = file_path.read_text().splitlines()
        if any(line for line in lines if line.startswith("# TODO:")):
            raise Exception(f"Please update {os.fspath(file_path)}.")


def _update_pip_packages(session: nox.Session) -> None:
    session.run(
        "pip-compile",
        "--generate-hashes",
        "--resolver=backtracking",
        "--upgrade",
        "./python/requirements.in",
    )
    session.run(
        "pip-compile",
        "--generate-hashes",
        "--resolver=backtracking",
        "--upgrade",
        "./python/tests/requirements.in",
    )


def _get_package_data(package):
    json_uri = f"https://registry.npmjs.org/{package}"
    with url_lib.urlopen(json_uri) as response:
        return json.loads(response.read())


def _update_npm_packages(session: nox.Session) -> None:
    pinned = {
        "vscode-languageclient",
        "@types/vscode",
        "@types/node",
        # TypeScript 7 (Go native compiler) drops the JS compiler API required by
        # ts-loader and typescript-eslint (<6.1.0). Keep TS capped at 6.0.x until both
        # tools support TS 7.
        "typescript",
        "typescript-eslint",
    }
    package_json_path = pathlib.Path(__file__).parent / "package.json"
    package_json = json.loads(package_json_path.read_text(encoding="utf-8"))

    for package in package_json["dependencies"]:
        if package not in pinned:
            data = _get_package_data(package)
            latest = "^" + data["dist-tags"]["latest"]
            package_json["dependencies"][package] = latest

    for package in package_json["devDependencies"]:
        if package not in pinned:
            data = _get_package_data(package)
            latest = "^" + data["dist-tags"]["latest"]
            package_json["devDependencies"][package] = latest

    if package_json["engines"]["vscode"] != package_json["devDependencies"]["@types/vscode"]:
        print("Please check VS Code engine version and @types/vscode version in package.json.")

    new_package_json = json.dumps(package_json, indent=4)
    if not new_package_json.endswith("\n"):
        new_package_json += "\n"
    package_json_path.write_text(new_package_json, encoding="utf-8")
    session.run("npm", "install", external=True)


def _setup_template_environment(session: nox.Session) -> None:
    session.install("wheel", "pip-tools")
    _update_pip_packages(session)
    _install_bundle(session)


@nox.session()
def setup(session: nox.Session) -> None:
    """Sets up the project for development."""
    _setup_template_environment(session)


@nox.session(python=["3.11", "3.12", "3.13", "3.14"])
def tests(session: nox.Session) -> None:
    """Runs all the tests for the extension."""
    session.install("-r", "./python/requirements.txt")
    session.install("-r", "python/tests/requirements.txt")
    session.run("pytest", "python/tests")


@nox.session(python=["3.11", "3.12", "3.13", "3.14"])
def lint(session: nox.Session) -> None:
    """Runs linter and formatter checks on python and typescript files."""
    session.install("-r", "./python/requirements.txt")
    session.install("-r", "python/tests/requirements.txt")

    session.install("pylint")
    session.run(
        "pylint",
        "-d",
        "W0511",
        "--ignore-paths=./python/tests/test_data",
        "./python",
        env={"PYTHONPATH": "python"},
    )
    session.run("pylint", "-d", "W0511", "noxfile.py")

    session.install("black")
    session.run("black", "--check", "./python")
    session.run("black", "--check", "noxfile.py")

    session.install("isort")
    session.run("isort", "--check", "./python")
    session.run("isort", "--check", "noxfile.py")

    session.run("npm", "run", "lint", external=True)


@nox.session()
def build_package(session: nox.Session) -> None:
    """Builds VSIX package for publishing."""
    _check_files(["README.md", "LICENSE", "SUPPORT.md"])
    _setup_template_environment(session)
    session.run("npm", "install", external=True)
    session.run("npm", "run", "vsce-package", external=True)


@nox.session()
def update_packages(session: nox.Session) -> None:
    """Update pip and npm packages."""
    session.install("wheel", "pip-tools")
    _update_pip_packages(session)
    _update_npm_packages(session)
