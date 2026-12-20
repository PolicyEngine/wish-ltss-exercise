"""The pin check drops only what upstream's wheel build excludes."""

import importlib.util
from pathlib import Path

import pytest

spec = importlib.util.spec_from_file_location(
    "verify_pins", Path(__file__).resolve().parents[1] / "scripts" / "verify_pins.py"
)
verify_pins = importlib.util.module_from_spec(spec)
spec.loader.exec_module(verify_pins)

PYPROJECT = """
[tool.hatch.build.targets.wheel]
packages = ["policyengine_us"]
exclude = ["policyengine_us/tests"]
"""


def test_reads_the_wheel_exclusions():
    assert verify_pins.wheel_exclusions(PYPROJECT) == ("policyengine_us/tests",)


def test_no_wheel_table_excludes_nothing():
    assert verify_pins.wheel_exclusions('[project]\nname = "x"\n') == ()


def test_glob_patterns_fail_closed():
    with pytest.raises(ValueError):
        verify_pins.wheel_exclusions('[tool.hatch.build.targets.wheel]\nexclude = ["policyengine_us/**/test_*.py"]\n')


def test_drops_the_excluded_folder_and_nothing_beside_it():
    tree = {
        "policyengine_us/tests/test_a.py": "1",
        "policyengine_us/tests/policy/b.yaml": "2",
        "policyengine_us/tests": "3",
        "policyengine_us/testsuite.py": "4",
        "policyengine_us/variables/x.py": "5",
    }
    kept, dropped = verify_pins.drop_excluded(tree, ("policyengine_us/tests",))
    assert dropped == 3
    assert kept == {"policyengine_us/testsuite.py": "4", "policyengine_us/variables/x.py": "5"}
