import subprocess
import sys
from pathlib import Path

import pytest

SAMPLE = (
    Path(__file__).parents[1] / "reference/telegram-signals/ChatExport_2026-11-02_sample"
)

CHECK = (
    "loaded = [name for name in sys.modules "
    "if name == 'telethon' or name.startswith('telethon.')]\n"
    "sys.exit(1 if loaded else 0)\n"
)


def run_isolated(code: str, *arguments: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-I", "-c", code, *arguments],
        capture_output=True,
        text=True,
    )


def test_importing_the_layers_does_not_load_the_sdk() -> None:
    code = (
        "import sys\n"
        "import analyst.app\n"
        "import analyst.adapters.telegram\n"
        "import analyst.adapters.cli\n" + CHECK
    )

    result = run_isolated(code)

    assert result.returncode == 0, result.stderr


@pytest.mark.slow
def test_a_saved_export_run_does_not_load_the_sdk() -> None:
    code = (
        "import sys\n"
        "from pathlib import Path\n"
        "from analyst.app import run\n"
        "from analyst.config import AnalystSettings\n"
        "next(run(Path(sys.argv[1]), AnalystSettings(source_mode='export', channel_id=None)))\n"
        + CHECK
    )

    result = run_isolated(code, str(SAMPLE))

    assert result.returncode == 0, result.stderr
