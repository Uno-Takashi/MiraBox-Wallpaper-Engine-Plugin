"""The dependency rule of the layers, checked on the source: inner layers never import outer ones.

domain  <-  application  <-  adapters  <-  composition roots (wallpaper_controls/__init__, library, main, adapters/cli)

- domain imports only a few standard modules (pure: no I/O, threads, clocks, processes, pictures or sockets)
- application imports the domain and the standard library (plus threading and time), never an adapter
- render takes plain view models: it imports neither the domain nor the application
- the source adapters (wallpaper_engine, audio, simulator) do not import the Stream Dock, render or cli adapters,
  nor PIL or websocket
- psutil only in the process finder, subprocess only in the runner, winreg only in the Steam discovery, comtypes and
  ctypes only in the Windows audio binding
"""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

PACKAGE = Path(__file__).resolve().parents[1] / "src" / "wallpaper_controls"
DOMAIN_STDLIB = {"__future__", "collections", "dataclasses", "enum", "math", "re", "typing", "unicodedata"}
APPLICATION_STDLIB = DOMAIN_STDLIB | {"contextlib", "threading", "time"}
THIRD_PARTY = {"psutil", "PIL", "websocket", "websockets", "ctypes", "comtypes", "subprocess", "winreg", "socket"}
SOURCES = ("wallpaper_engine", "audio", "simulator")
COMPOSITION_ROOTS = {"wallpaper_controls", "wallpaper_controls.library", "wallpaper_controls.main",
                     "wallpaper_controls.adapters.cli.app"}  # fmt: skip


def module_name(path: Path) -> str:
    parts = path.relative_to(PACKAGE.parent).with_suffix("").parts
    return ".".join(parts[:-1] if parts[-1] == "__init__" else parts)


def imports(path: Path) -> set[str]:
    """Absolute names of everything a module imports (relative imports resolved)."""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    package = module_name(path) if path.name == "__init__.py" else module_name(path).rpartition(".")[0]
    found = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            found |= {a.name for a in node.names}
        elif isinstance(node, ast.ImportFrom):
            if node.level:
                base = package.split(".")
                base = base[: len(base) - node.level + 1]
                name = ".".join(base + ([node.module] if node.module else []))
            else:
                name = node.module or ""
            found.add(name)
            found |= {f"{name}.{a.name}" for a in node.names}
    return found


MODULES = sorted(PACKAGE.rglob("*.py"))


def layer(name: str) -> str:
    parts = name.split(".")
    return parts[1] if len(parts) > 1 else "root"


def adapter(name: str) -> str:
    parts = name.split(".")
    return parts[2] if len(parts) > 2 and parts[1] == "adapters" else ""


def top(name: str) -> str:
    return name.split(".")[0]


def test_every_module_is_seen():
    names = {module_name(p) for p in MODULES}
    assert {
        "wallpaper_controls.domain.commands",
        "wallpaper_controls.application.engine",
        "wallpaper_controls.main",
    } <= names
    assert {
        "wallpaper_controls.adapters.audio.windows_api",
        "wallpaper_controls.adapters.wallpaper_engine.files",
    } <= names


@pytest.mark.parametrize("path", MODULES, ids=lambda p: module_name(p))
def test_dependency_rule(path):
    name = module_name(path)
    used = imports(path)
    ours = {u for u in used if top(u) == "wallpaper_controls"}
    others = {top(u) for u in used if top(u) != "wallpaper_controls"}
    if layer(name) == "domain":
        assert all(layer(u) == "domain" for u in ours), ours
        assert others <= DOMAIN_STDLIB, others - DOMAIN_STDLIB
    elif layer(name) == "application":
        assert all(layer(u) in ("domain", "application") for u in ours), ours
        assert others <= APPLICATION_STDLIB, others - APPLICATION_STDLIB
    elif adapter(name) == "render":
        assert not {u for u in ours if layer(u) in ("domain", "application")}, ours
    elif adapter(name) in SOURCES:
        assert not {u for u in ours if adapter(u) in ("streamdock", "render", "cli")}, ours
        assert not others & {"PIL", "websocket", "websockets"}, others
    if name not in COMPOSITION_ROOTS:
        assert not {u for u in ours if u.split(".")[1:2] in (["library"], ["main"])}, (
            f"{name} imports a composition root"
        )


@pytest.mark.parametrize("path", MODULES, ids=lambda p: module_name(p))
def test_inner_layers_use_no_process_picture_or_socket_library(path):
    if layer(module_name(path)) in ("domain", "application"):
        assert not {top(u) for u in imports(path)} & THIRD_PARTY


def _users(library: str) -> set[str]:
    return {module_name(p) for p in MODULES if library in {top(u) for u in imports(p)}}


def test_risky_libraries_stay_in_their_adapters():
    assert _users("psutil") <= {"wallpaper_controls.adapters.wallpaper_engine.processes"}
    assert _users("subprocess") <= {"wallpaper_controls.adapters.wallpaper_engine.runner"}
    assert _users("winreg") <= {"wallpaper_controls.adapters.wallpaper_engine.install"}
    assert _users("comtypes") <= {"wallpaper_controls.adapters.audio.windows_api"}
    assert _users("ctypes") <= {"wallpaper_controls.adapters.audio.windows_api"}
    assert all(adapter(m) in ("render", "streamdock") for m in _users("PIL")), _users("PIL")


def test_the_command_line_needs_neither_pillow_nor_websocket():
    cli = PACKAGE / "adapters" / "cli" / "app.py"
    assert not {top(u) for u in imports(cli)} & {"PIL", "websocket"}
    assert not {u for u in imports(cli) if adapter(u) in ("streamdock", "render")}


def test_nothing_uses_a_shell():
    for path in MODULES:
        text = path.read_text(encoding="utf-8")
        assert "shell=True" not in text and "os.system" not in text and "os.popen" not in text, module_name(path)


def test_the_checker_resolves_relative_imports():
    used = imports(PACKAGE / "application" / "engine.py")
    assert "wallpaper_controls.domain.commands" in used and "wallpaper_controls.application.ports" in used


def test_wallpaper_engines_files_are_opened_read_only():
    """FR-005: the adapters that touch Wallpaper Engine's and Steam's files never write, move or delete."""
    for path in (PACKAGE / "adapters" / "wallpaper_engine").glob("*.py"):
        text = path.read_text(encoding="utf-8")
        for forbidden in ('"w"', "'w'", '"a"', "write_text", "write_bytes", "unlink", "rename", "rmtree", "remove("):
            assert forbidden not in text, f"{path.name}: {forbidden}"
