"""The architecture's dependency rule and the closed vocabulary: the domain depends only on its value
types and Protocols, and the names it emits are the contract's (architecture, "Dependency rules"; contract §6.3)."""

from __future__ import annotations

import ast
import json
import re
import sys
from pathlib import Path
from typing import get_args

from analyst.domain.signals.vocabulary import (
    DIVERGENCE_MARKERS,
    IMPORTANCES,
    IMPORTANT,
    MARKERS,
    NO_SIGNAL_KINDS,
    SIGNAL_ACTIONS,
    UNCERTAINTY_KINDS,
    WIRE_NOTES,
    DivergenceMarker,
    Marker,
    NoSignalKind,
    ScopeKind,
    SignalAction,
    UncertaintyKind,
    WireNote,
)

ROOT = Path(__file__).resolve().parents[1]
DOMAIN = ROOT / "src" / "analyst" / "domain"
CONTRACT = ROOT / "docs" / "workloads" / "telegram-signals-contract.md"
SCHEMA = ROOT / "reference" / "telegram-signals" / "expectations" / "schema.json"

FORBIDDEN_IN_DOMAIN = ("analyst.adapters", "analyst.app", "analyst.config", "analyst.ports.impl", "telethon", "telegram", "pyrogram", "grpc", "reference")
ALLOWED_THIRD_PARTY = ("pydantic", "__future__")


def domain_modules() -> list[tuple[Path, ast.Module]]:
    modules: list[tuple[Path, ast.Module]] = []
    for path in sorted(DOMAIN.rglob("*.py")):
        modules.append((path, ast.parse(path.read_text(encoding="utf-8"), filename=str(path))))
    return modules


def imported_names(tree: ast.Module) -> list[str]:
    """Absolute imports only: a relative import stays inside the package it is written in."""
    names: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module is not None:
            names.append(node.module)
    return names


def test_the_domain_imports_no_adapter_port_implementation_or_source() -> None:
    """The domain owns common observations, temporal deal rules and result meaning; nothing of the
    edges (architecture: dependency rules). Only composition knows concrete implementations."""
    offenders: list[str] = []
    for path, tree in domain_modules():
        for name in imported_names(tree):
            if name.startswith(FORBIDDEN_IN_DOMAIN):
                offenders.append(f"{path.relative_to(ROOT)} imports {name}")
    assert offenders == []


def test_the_domain_imports_only_its_own_packages_and_pydantic() -> None:
    allowed_roots = ("analyst.domain", "analyst.ports") + ALLOWED_THIRD_PARTY
    offenders: list[str] = []
    for path, tree in domain_modules():
        for name in imported_names(tree):
            if name.split(".")[0] in {"analyst", "telethon", "telegram", "pyrogram", "grpc"} and not name.startswith(allowed_roots):
                offenders.append(f"{path.relative_to(ROOT)} imports {name}")
            elif not name.startswith(("analyst", "__future__", "pydantic")) and name.split(".")[0] not in STDLIB:
                offenders.append(f"{path.relative_to(ROOT)} imports {name}")
    assert offenders == []


STDLIB = frozenset(sys.stdlib_module_names)


def test_the_ports_import_only_the_domain() -> None:
    for path in sorted((ROOT / "src" / "analyst" / "ports").rglob("*.py")):
        for name in imported_names(ast.parse(path.read_text(encoding="utf-8"), filename=str(path))):
            if name.startswith("analyst"):
                assert name.startswith("analyst.domain"), f"{path.name} imports {name}"


PROFILES = ROOT / "src" / "analyst" / "profiles"


def test_the_profiles_import_only_the_domain_and_the_ports() -> None:
    """A profile depends on the core contracts it implements and on the domain's value types — never on an
    adapter, the application flow, the composition or a vendor (architecture: dependency rules)."""
    offenders: list[str] = []
    for path in sorted(PROFILES.rglob("*.py")):
        for name in imported_names(ast.parse(path.read_text(encoding="utf-8"), filename=str(path))):
            root = name.split(".")[0]
            if name.startswith("analyst") and not name.startswith(("analyst.domain", "analyst.ports", "analyst.profiles")):
                offenders.append(f"{path.relative_to(ROOT)} imports {name}")
            elif not name.startswith("analyst") and root not in STDLIB and root not in (*ALLOWED_THIRD_PARTY, "re"):
                offenders.append(f"{path.relative_to(ROOT)} imports {name}")
    assert offenders == []


def test_the_profiles_hold_no_corpus_path_or_reader() -> None:
    """The channel reference is test input: a profile reads observations, never the export or the corpus."""
    suspects: list[str] = []
    for path in sorted(PROFILES.rglob("*.py")):
        text = path.read_text(encoding="utf-8")
        for needle in ("reference/", "ChatExport", "cases.json", "ExportReader", "expectations"):
            if needle in text:
                suspects.append(f"{path.relative_to(ROOT)} names {needle}")
    assert suspects == []


def test_the_domain_holds_no_channel_grammar_or_reference_data() -> None:
    """No tag pattern, no Russian phrase, no reference corpus path inside deal logic (architecture; task conventions)."""
    suspects: list[str] = []
    for path, _tree in domain_modules():
        text = path.read_text(encoding="utf-8")
        for pattern in (r'reference/', r'"#?[a-z]+_[ls]_\d+"', r'"с текущих"', r'"отложк', r'"без бу"', r'"закрыл'):
            for match in re.finditer(pattern, text, flags=re.IGNORECASE):
                line = text.count("\n", 0, match.start()) + 1
                suspects.append(f"{path.relative_to(ROOT)}:{line}: {match.group(0)!r}")
    assert suspects == [], "channel grammar or reference data inside the domain"


def test_the_marker_vocabulary_is_the_contracts_table_and_the_schemas_enum() -> None:
    contract = CONTRACT.read_text(encoding="utf-8")
    table = contract.split("### 6.3 The marker vocabulary", 1)[1].split("| Wire note |", 1)[0]
    rows = tuple(re.findall(r"^\| `([a-z_]+)` \|", table, flags=re.MULTILINE))
    schema = json.loads(SCHEMA.read_text(encoding="utf-8"))["$defs"]
    assert rows == MARKERS == get_args(Marker) == tuple(schema["marker"]["enum"])
    wire_table = contract.split("| Wire note | The limit it names |", 1)[1].split("| Divergence marker |", 1)[0]
    assert tuple(re.findall(r"^\| `([a-z_]+)` \|", wire_table, flags=re.MULTILINE)) == WIRE_NOTES == get_args(WireNote) == tuple(schema["wireNote"]["enum"])
    divergence_table = contract.split("| Divergence marker | The prediction |", 1)[1].split("## 7.", 1)[0]
    assert tuple(re.findall(r"^\| `([a-z_]+)` \|", divergence_table, flags=re.MULTILINE)) == DIVERGENCE_MARKERS == get_args(DivergenceMarker) == tuple(schema["divergenceMarker"]["enum"])
    assert tuple(schema["action"]["enum"]) == SIGNAL_ACTIONS + NO_SIGNAL_KINDS + ("retraction",)
    assert SIGNAL_ACTIONS == get_args(SignalAction) and NO_SIGNAL_KINDS == get_args(NoSignalKind)
    assert tuple(schema["uncertaintyKind"]["enum"]) == UNCERTAINTY_KINDS == get_args(UncertaintyKind)
    assert tuple(schema["ledgerState"]["enum"]) == ("open", "announced", "withdrawn", "closed", "unknown")
    assert tuple(schema["result"]["properties"]["importance"]["enum"]) == IMPORTANCES == (IMPORTANT,) == ("important",) and "`important`" in contract  # O33
    assert tuple(schema["scope"]["properties"]["kind"]["enum"]) == get_args(ScopeKind)
    for action in SIGNAL_ACTIONS + NO_SIGNAL_KINDS + ("retraction",):
        assert f"`{action}`" in contract, action


def test_the_engine_is_a_pure_fold_with_no_clock_or_io() -> None:
    source = (DOMAIN / "channel" / "engine.py").read_text(encoding="utf-8")
    for forbidden in ("datetime.now", "utcnow", "time.time", "monotonic", r"\bopen\(", r"\bPath\(", r"\bprint\(", "requests", "socket", r"\binput\("):
        assert re.search(forbidden, source) is None, f"the engine must not touch {forbidden}"
    assert "class DealEngine" in source and "def apply(self, fact: Fact) -> tuple[Result, ...]" in source


APP = ROOT / "src" / "analyst" / "app"


def test_the_application_flow_imports_only_the_domain_and_the_ports() -> None:
    """``flow``, ``pipeline`` and ``live`` — the application flow — depend on the contracts and the domain
    and nothing else: no adapter, no profile, no settings and not the composition (architecture, dependency
    rules). ``live`` is the loop that drives ``pipeline``'s own fold and may import it; it knows no
    Telegram, no client and no settings: a source supplies observations, whatever it is."""
    offenders: list[str] = []
    for name, allowed in (
        ("flow.py", ("analyst.domain", "analyst.ports")),
        ("pipeline.py", ("analyst.domain", "analyst.ports")),
        ("live.py", ("analyst.domain", "analyst.ports", "analyst.app.pipeline")),
    ):
        for imported in imported_names(ast.parse((APP / name).read_text(encoding="utf-8"), filename=name)):
            if imported.startswith("analyst") and not imported.startswith(allowed):
                offenders.append(f"app/{name} imports {imported}")
    assert offenders == []


def test_only_the_composition_knows_the_concrete_implementations() -> None:
    """``app/composition.py`` is the one module outside ``adapters/`` that imports an adapter, a profile or the
    settings; nothing under the domain, the ports, the profiles or the rest of the application layer does —
    a source or provider choice is resolved once, there (architecture, "The rule")."""
    offenders: list[str] = []
    for folder in (APP, PROFILES, ROOT / "src" / "analyst" / "ports", DOMAIN):
        for path in sorted(folder.rglob("*.py")):
            if path.name == "composition.py":
                continue
            for imported in imported_names(ast.parse(path.read_text(encoding="utf-8"), filename=str(path))):
                if imported.startswith(("analyst.adapters", "analyst.config")) or (folder == APP and imported.startswith("analyst.profiles")):
                    offenders.append(f"{path.relative_to(ROOT)} imports {imported}")
    assert offenders == []


def test_the_cli_composes_and_prints_and_holds_no_engine_logic() -> None:
    """The CLI is a thin composition over the composition root: it builds no engine, profile or extractor of
    its own, no source and no client, and interprets nothing (architecture: ``adapters/cli/``)."""
    for path in sorted((ROOT / "src" / "analyst" / "adapters" / "cli").rglob("*.py")):
        text = path.read_text(encoding="utf-8")
        for forbidden in ("DealEngine(", "MozartProfile(", "ChartExtractor(", "ExportReader(root", "BotApiTelegramClient(", "LiveTelegramSource("):
            assert forbidden not in text, f"{path.name} builds {forbidden}"
    run_source = (ROOT / "src" / "analyst" / "adapters" / "cli" / "run.py").read_text(encoding="utf-8")
    assert "compose(settings)" in run_source
    live_source = (ROOT / "src" / "analyst" / "adapters" / "cli" / "live.py").read_text(encoding="utf-8")
    assert "compose(settings)" in live_source and "run_live(" in live_source


def _bot_api_imports(tree: ast.AST, *, deferred: bool) -> list[tuple[bool, int]]:
    """The ``telegram`` imports under a tree node, each with whether it runs only when a function is called
    — or never, under ``TYPE_CHECKING`` — and its line."""
    found: list[tuple[bool, int]] = []
    for node in ast.iter_child_nodes(tree):
        inside = (
            deferred
            or isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
            or (isinstance(node, ast.If) and isinstance(node.test, ast.Name) and node.test.id == "TYPE_CHECKING")
        )
        if isinstance(node, ast.Import):
            names = [alias.name for alias in node.names]
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module is not None:
            names = [node.module]
        else:
            names = []
        if any(name == "telegram" or name.startswith("telegram.") for name in names):
            found.append((inside, node.lineno if isinstance(node, (ast.Import, ast.ImportFrom)) else 0))
        found.extend(_bot_api_imports(node, deferred=inside))
    return found


def test_the_bot_api_library_is_used_by_the_live_adapter_alone_and_never_at_import_time() -> None:
    """Roadmap Phase 7: python-telegram-bot is a regular dependency behind the client interface of the live
    adapter. Only that module imports it, and only where nothing runs at import time — inside a function,
    or under ``TYPE_CHECKING`` for annotations — so importing the package, the CLI or the composition
    never loads it (the domain is held to more still: it imports none of it, above)."""
    users: list[str] = []
    at_import_time: list[str] = []
    for path in sorted((ROOT / "src" / "analyst").rglob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for deferred, line in _bot_api_imports(tree, deferred=False):
            users.append(path.relative_to(ROOT).as_posix())
            if not deferred:
                at_import_time.append(f"{path.relative_to(ROOT).as_posix()}:{line}")
    assert users and set(users) == {"src/analyst/adapters/telegram/live.py"}
    assert at_import_time == []


def test_type_ignores_stay_narrow() -> None:
    """Strict typing is kept: a ``# type: ignore`` is a stub gap, forced and narrow. The package carries
    exactly the two the untyped OCR vendor package forced before Phase 5 — none for the Bot API library,
    which ships its own types — and each names its error code."""
    found: list[str] = []
    for path in sorted((ROOT / "src" / "analyst").rglob("*.py")):
        for line in path.read_text(encoding="utf-8").splitlines():
            if "# type: ignore" in line:
                found.append(f"{path.relative_to(ROOT).as_posix()}{line.split('# type: ignore', 1)[1].split('—')[0].strip()}")
    assert found == [
        "src/analyst/adapters/ocr/rapidocr.py[import-untyped]",
        "src/analyst/adapters/ocr/rapidocr.py[operator]",
    ], found
