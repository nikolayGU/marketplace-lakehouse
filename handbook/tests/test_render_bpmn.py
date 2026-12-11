"""render_bpmn writes SVG that ends with a newline (pre-commit end-of-file-fixer)."""

import importlib.util
import sys
import types
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "docs/diagrams/d12-order-process/render_bpmn.py"


def load() -> types.ModuleType:
    fake = types.ModuleType("playwright.sync_api")
    fake.sync_playwright = lambda: None  # type: ignore[attr-defined]
    sys.modules.setdefault("playwright", types.ModuleType("playwright"))
    sys.modules["playwright.sync_api"] = fake
    spec = importlib.util.spec_from_file_location("render_bpmn_under_test", SCRIPT)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_svg_file_ends_with_newline(tmp_path: Path) -> None:
    module = load()
    target = tmp_path / "x.svg"
    module.write_svg(target, "<svg></svg>")
    assert target.read_text(encoding="utf-8") == "<svg></svg>\n"
    module.write_svg(target, "<svg></svg>\n")
    assert target.read_text(encoding="utf-8") == "<svg></svg>\n"


class FakePage:
    def on(self, *_args: object) -> None: ...
    def set_content(self, *_args: object) -> None: ...
    def add_script_tag(self, **_kwargs: object) -> None: ...
    def set_viewport_size(self, *_args: object) -> None: ...

    def evaluate(self, script: str, *_args: object) -> dict | None:
        return {"warnings": [], "svg": "<svg/>"} if "importXML" in script else None

    def locator(self, *_args: object) -> "FakePage":
        return self

    def screenshot(self, path: str) -> None:
        Path(path).write_bytes(b"png")


class FakePlaywright:
    def __enter__(self) -> "FakePlaywright":
        return self

    def __exit__(self, *_args: object) -> None: ...

    @property
    def chromium(self) -> "FakePlaywright":
        return self

    def launch(self) -> "FakePlaywright":
        return self

    def new_page(self, **_kwargs: object) -> FakePage:
        return FakePage()

    def close(self) -> None: ...


def test_main_writes_svg_ending_with_newline(tmp_path: Path) -> None:
    module = load()
    module.sync_playwright = FakePlaywright
    bpmn, viewer = tmp_path / "p.bpmn", tmp_path / "viewer.js"
    bpmn.write_text("<x/>", encoding="utf-8")
    viewer.write_text("//", encoding="utf-8")
    module.main(bpmn, viewer, tmp_path)
    assert (tmp_path / "p.svg").read_text(encoding="utf-8") == "<svg/>\n"
