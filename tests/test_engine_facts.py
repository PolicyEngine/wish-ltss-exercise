"""Facts about the pinned engine that this repository's text and copies rest on.

A failure here after a version change isn't a bug by itself: it means someone
must look at what changed, then update the copy, the text or the list.
"""

import hashlib
import re
from pathlib import Path

import policyengine_us
import pytest
from policyengine_us.system import system

from wish_ltss import pins

ROOT = Path(__file__).resolve().parents[1]
ENGINE = Path(policyengine_us.__file__).parent

# scenarios.py copies these formulas and adds the levy to each copy.
COPIED = {
    "variables/gov/irs/tax/payroll/medicare/employee_medicare_tax.py": "79f521de5dc13968923850638e17be17ecb8718b35d0cc0fc29acf1a79dd6365",
    "variables/gov/irs/tax/self_employment/taxable_self_employment_income.py": "1f5168a8dd568d5f236209f9e761bdbe799b5049104858dfaffb447820d4a9b4",
    "variables/gov/irs/tax/self_employment/self_employment_medicare_tax.py": "79c731f4b9cd8fb7401f38fd9d9b483d9b02ec051b3db3c1a1a72d5d07d7160d",
    "variables/gov/simulation/employer_payroll_tax_incidence/employer_payroll_tax_fixed_employer_cost_change.py": "1544c17e9c27264bff3c2e01cd48dac88ac4afa7c9b5bbb448153aebabbfd427",
}

# Every file that names Medicare and reads some rate. The README covers those
# that read the three rates the levy raises; the rest read other rates, such as
# the Additional Medicare Tax's.
RATE_READERS = set((ROOT / "tests/data/medicare_rate_readers.txt").read_text().split())

# The inputs piece B leaves at the screen's defaults, without other states' own.
INPUTS_AT_DEFAULT = set((ROOT / "tests/data/screen_inputs_at_default.txt").read_text().split())


def rate_readers() -> set[str]:
    found = set()
    for path in ENGINE.rglob("*.py"):
        text = path.read_text(encoding="utf-8")
        if re.search(r"\bmedicare\b", text) and re.search(r"\.rate\b|\"rate\"", text):
            found.add(path.relative_to(ENGINE).as_posix())
    return {name for name in found if not name.startswith("tests/")}


def inputs_at_default() -> set[str]:
    source = (ROOT / "src/wish_ltss/population.py").read_text()
    return {
        name
        for name, variable in system.variables.items()
        if re.match(r"(tx_|de_|wa_)?medicaid_ltss_", name)
        and not variable.formulas
        and not getattr(variable, "adds", None)
        and not getattr(variable, "subtracts", None)
        and f'"{name}"' not in source
    }


@pytest.mark.parametrize("name", COPIED)
def test_the_copied_formulas_havent_changed_upstream(name):
    assert hashlib.sha256((ENGINE / name).read_bytes()).hexdigest() == COPIED[name]


def test_no_new_code_reads_the_medicare_rates():
    found = rate_readers()
    assert found == RATE_READERS, {"new": found - RATE_READERS, "gone": RATE_READERS - found}


def test_the_list_of_screen_inputs_left_at_default_is_complete():
    found = inputs_at_default()
    assert found == INPUTS_AT_DEFAULT, {"new": found - INPUTS_AT_DEFAULT, "gone": INPUTS_AT_DEFAULT - found}


def test_the_2026_home_equity_limits_are_the_ones_the_readme_states():
    limits = system.parameters("2026-07-01").gov.hhs.medicaid.eligibility.long_term_care.home_equity
    assert (limits.minimum_limit, limits.limit) == (752_000, 1_130_000)
    readme = (ROOT / "README.md").read_text()
    assert "$752,000" in readme and "$1,130,000" in readme


def test_the_screen_has_the_30_states_the_summary_counts():
    financial = system.parameters("2026-07-01").gov.hhs.medicaid.eligibility.long_term_care.financial
    states = {name for name in financial._children if len(name) == 2 and "special_income_limit" in financial[name]._children}
    assert len(states) == 30 and {"tx", "de", "wa"} <= states
    assert (ROOT / "docs/brookings-ltss-summary.md").read_text().count("30 states") == 2


def test_the_readme_names_the_pins():
    readme = (ROOT / "README.md").read_text()
    for pin in (pins.POLICYENGINE_US_VERSION, pins.POLICYENGINE_US_COMMIT, pins.POLICYENGINE_CORE_VERSION):
        assert pin in readme
