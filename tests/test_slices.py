"""Household slices give the answers a run over every household at once gives."""

import os
from types import SimpleNamespace

import numpy as np
import pytest

from test_run_financing import run_financing
from wish_ltss import decompose, pins
from wish_ltss.scenarios import LEVIES, reform_for, surcharge
from wish_ltss.slices import SlicedYear, slice_labels

YEAR = pins.YEAR


def test_labels_use_every_slice_and_split_two_ways():
    for households, slices in ((10, 3), (57_240, 10), (57_240, 13), (7, 7)):
        plain = slice_labels(households, slices)
        striped = slice_labels(households, slices, striped=True)
        for labels in (plain, striped):
            sizes = np.bincount(labels, minlength=slices)
            assert labels.shape == (households,) and sizes.max() - sizes.min() <= 1 and sizes.min() > 0
        assert np.all(np.diff(plain) >= 0)
    assert not np.array_equal(slice_labels(10, 3), slice_labels(10, 3, striped=True))


def test_values_add_up_to_their_own_household():
    part = SlicedYear.__new__(SlicedYear)
    part.households, part.rows = 3, {"person": np.array([2, 0, 2, 1])}
    np.testing.assert_array_equal(part.map_result([1.0, 2.0, 4.0, 8.0], "person", "household"), [2, 8, 5])
    with pytest.raises(ValueError):
        part.map_result([1.0], "household", "person")
    part.year = YEAR
    with pytest.raises(ValueError):
        part.calculate("age", YEAR - 1)


# Eight people in five households: the saved current law that slices are checked against.
HOMES = np.array([100, 101, 102, 103, 104])
HOME_OF = np.array([0, 0, 1, 2, 2, 2, 3, 4])
SAVED = {
    "person_id": np.arange(10, 18),
    "household_id": HOMES,
    "row_person": HOME_OF,
    "is_head": np.array([1.0, 0, 1, 1, 0, 0, 1, 1]),
    "head_age": np.array([40.0, 50, 60, 70, 80]),
    "state": np.array(["TX", "DE", "WA", "TX", "NJ"]),
    "employment_base": np.arange(8) * 1000.0,
    "wages_base": np.arange(8) * 900.0,
    "se_base": np.arange(8) * 10.0,
}


def side(people, homes=None, **changes):
    """A stand-in for one simulation holding these rows of the saved current law."""
    people = np.asarray(people, dtype=int)
    homes = np.unique(HOME_OF[people]) if homes is None else np.asarray(homes)
    members = np.searchsorted(homes, HOME_OF[people])
    stored = {
        "is_household_head": SAVED["is_head"][people],
        "age": SAVED["head_age"][HOME_OF[people]],
        "employment_income": SAVED["employment_base"][people],
        "payroll_tax_gross_wages": SAVED["wages_base"][people],
        "taxable_self_employment_income": SAVED["se_base"][people],
        **changes,
    }
    return SimpleNamespace(
        populations={
            "person": SimpleNamespace(ids=SAVED["person_id"][people]),
            "household": SimpleNamespace(ids=HOMES[homes], members_entity_id=changes.get("members", members)),
        },
        annual=lambda name, map_to=None: stored[name],
        calculate=lambda name, period, decode_enums=None: changes.get("state", SAVED["state"][homes]),
        map_result=lambda values, source, target: np.bincount(members, weights=values, minlength=len(homes)),
    )


def slice_of(people, branch=None, **changes):
    sim = side(people)
    sim.baseline = side(people, **changes) if branch is None else branch
    return sim


def test_slices_that_cover_everyone_once_pass():
    check = run_financing.SliceCheck(SAVED)
    check(slice_of([0, 1, 2]))
    check(slice_of([3, 4, 5, 6, 7]))
    gaps = check.finish()
    assert len(gaps) == 8 and set(gaps.values()) == {0.0}


def test_a_missed_or_repeated_slice_fails():
    for parts in ([[0, 1, 2]], [[0, 1, 2], [0, 1, 2], [3, 4, 5, 6, 7]], []):
        check = run_financing.SliceCheck(SAVED)
        for people in parts:
            check(slice_of(people))
        with pytest.raises(RuntimeError, match="missed|repeated"):
            check.finish()


def test_a_branch_that_omits_repeats_or_reorders_people_fails():
    for branch in ([0, 1], [0, 1, 2, 2], [1, 0, 2], [3, 4, 5]):
        with pytest.raises(RuntimeError, match="holds other person rows"):
            run_financing.SliceCheck(SAVED)(slice_of([0, 1, 2], branch=side(branch)))
    with pytest.raises(RuntimeError, match="holds other household rows"):
        run_financing.SliceCheck(SAVED)(slice_of([0, 1, 2], branch=side([0, 1, 2], homes=[0, 1, 2])))
    with pytest.raises(RuntimeError, match="empty"):
        run_financing.SliceCheck(SAVED)(slice_of([]))
    no_branch = side([0, 1, 2])
    no_branch.baseline = None
    with pytest.raises(RuntimeError, match="no baseline branch"):
        run_financing.SliceCheck(SAVED)(no_branch)


@pytest.mark.parametrize(
    "changes",
    [
        {"members": np.array([0, 1, 1])},
        {"is_household_head": np.array([0.0, 1, 1])},
        {"age": np.array([41.0, 41, 50])},
        {"state": np.array(["TX", "WA"])},
        {"employment_income": np.array([0.0, 1000, 2001])},
        {"payroll_tax_gross_wages": np.array([1.0, 900, 1800])},
        {"taxable_self_employment_income": np.array([0.0, 11, 20])},
    ],
    ids=lambda changes: next(iter(changes)),
)
def test_a_branch_with_other_values_or_households_fails(changes):
    with pytest.raises(RuntimeError, match="differs from the saved baseline"):
        run_financing.SliceCheck(SAVED)(slice_of([0, 1, 2], **changes))


@pytest.mark.parametrize("members", [[0, 0, -1], [0, 0, 2], [0.0, 0.0, 1.0]])
@pytest.mark.parametrize("branch", [True, False])
def test_a_household_index_outside_the_slice_fails(members, branch):
    sim = slice_of([0, 1, 2])
    household = (sim.baseline if branch else sim).populations["household"]
    household.members_entity_id = np.array(members)
    with pytest.raises(RuntimeError, match="households it doesn't hold"):
        run_financing.SliceCheck(SAVED)(sim)


def test_a_monthly_stock_is_refused():
    fine = SimpleNamespace(name="ssi", definition_period="month", quantity_type="flow")
    decompose.check_adds_up(fine)
    decompose.check_adds_up(SimpleNamespace(name="age", definition_period="year", quantity_type="stock"))
    with pytest.raises(RuntimeError, match="monthly stock"):
        decompose.check_adds_up(SimpleNamespace(name="x", definition_period="month", quantity_type="stock"))


@pytest.fixture(scope="module")
def sample():
    """Every 400th household of the pinned file, about 140 of them."""
    from policyengine_us.data.dataset_schema import USSingleYearDataset

    try:
        file = pins.check_dataset()
    except Exception as error:
        if os.environ.get("CI"):
            raise
        pytest.skip(f"needs the pinned population file: {error}")
    whole = USSingleYearDataset(file_path=str(file))
    homes = whole.household.iloc[::400]
    person = whole.person[whole.person.person_household_id.isin(homes.household_id)]
    tables = {"household": homes, "person": person}
    for entity in ("tax_unit", "spm_unit", "family", "marital_unit"):
        table = getattr(whole, entity)
        tables[entity] = table[table[f"{entity}_id"].isin(person[f"person_{entity}_id"])]
    return USSingleYearDataset(**{k: v.copy() for k, v in tables.items()}, time_period=int(whole.time_period))


@pytest.fixture(scope="module")
def current_law(sample):
    from policyengine_us import Microsimulation

    return run_financing.baseline_arrays(Microsimulation(dataset=sample))


@pytest.mark.parametrize("scenario", ["hr4289", "arc_exempt_61"])
def test_sliced_leaves_equal_a_run_over_everyone(sample, current_law, scenario):
    """The production path, split two ways, against one simulation of the whole sample."""
    from policyengine_us import Microsimulation

    levy = LEVIES[scenario]
    whole = Microsimulation(dataset=sample, reform=reform_for(levy))
    names = decompose.leaf_variables(whole.tax_benefit_system, YEAR)
    expected = decompose.leaf_values(whole, YEAR)
    levy_parts = surcharge(whole, levy, YEAR)
    leaves = {k[len(run_financing.LEAF_PREFIX):]: v for k, v in current_law.items() if k.startswith(run_financing.LEAF_PREFIX)}
    worker = (current_law["wages_base"] > 0) | (current_law["se_base"] > 0) | (current_law["employment_base"] > 0)
    liable = worker & (current_law["age"] < levy.exempt_age)
    untouched = np.bincount(current_law["row_person"], weights=liable) == 0
    assert 0 < untouched.sum() < len(untouched)
    assert np.any(expected["net_income"] != leaves["net_income"])
    if levy.has_exemption:
        assert np.any(worker & ~liable)

    for slices, striped in ((2, False), (3, True)):
        built = []

        def build(dataset, reform):
            built.append(dataset.household.household_id.to_numpy())
            return Microsimulation(dataset=dataset, reform=reform)

        parts, found_names, gaps = run_financing.run_slices(build, sample, levy, current_law, slices, striped)
        homes = current_law["household_id"]
        wanted = [homes[k::3] for k in range(3)] if striped else np.array_split(homes, 2)
        assert len(built) == slices
        for got, want in zip(built, wanted, strict=True):
            np.testing.assert_array_equal(got, want)
        assert found_names == names and len(gaps) == 11

        got = decompose.leaf_values(parts, YEAR, names)
        assert set(got) == set(expected)
        for key, value in expected.items():
            np.testing.assert_allclose(got[key], value, rtol=1e-6, atol=0.01, err_msg=key)
            # Whole and sliced runs round in the same places, so an untouched household's
            # benefits don't move. (An exemption's own formulas may round taxes differently.)
            if key.startswith("benefit:") or not levy.has_exemption:
                np.testing.assert_allclose(got[key][untouched], leaves[key][untouched], rtol=1e-12, atol=1e-9, err_msg=key)
        weight = current_law["household_weight"]
        assert run_financing.untouched_households(got, leaves, untouched, weight)["leaves_failing"] == []
        for key, value in surcharge(parts, levy, YEAR).items():
            np.testing.assert_allclose(value, levy_parts[key], rtol=1e-6, atol=0.01, err_msg=key)
        if levy.has_exemption:
            employer = parts.annual("wish_employer_levy")
            np.testing.assert_allclose(employer, decompose.annual(whole, "wish_employer_levy", YEAR), rtol=1e-6)
            assert employer.sum() > 0 and np.all(employer[~liable] == 0)
        for name in run_financing.NATIONAL_VARIABLES:
            assert run_financing.weighted_total(parts, name) == pytest.approx(
                run_financing.weighted_total(whole, name), rel=1e-7, abs=1.0
            ), name
