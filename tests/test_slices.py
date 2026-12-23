"""Household slices give the answers a run over every household at once gives."""

import numpy as np
import pytest

from wish_ltss import decompose, pins
from wish_ltss.scenarios import LEVIES, reform_for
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


@pytest.fixture(scope="module")
def sample():
    """Every 400th household of the pinned file, about 140 of them."""
    from policyengine_us.data.dataset_schema import USSingleYearDataset

    try:
        path = pins.check_dataset()
    except Exception as error:
        pytest.skip(f"needs the pinned population file: {error}")
    whole = USSingleYearDataset(file_path=str(path))
    homes = whole.household.iloc[::400]
    person = whole.person[whole.person.person_household_id.isin(homes.household_id)]
    tables = {"household": homes, "person": person}
    for entity in ("tax_unit", "spm_unit", "family", "marital_unit"):
        table = getattr(whole, entity)
        tables[entity] = table[table[f"{entity}_id"].isin(person[f"person_{entity}_id"])]
    return USSingleYearDataset(**{k: v.copy() for k, v in tables.items()}, time_period=int(whole.time_period))


@pytest.mark.parametrize("scenario", ["hr4289", "arc_exempt_61"])
def test_sliced_leaves_equal_a_run_over_everyone(sample, scenario):
    from policyengine_us import Microsimulation
    from policyengine_us.system import system

    from test_run_financing import run_financing

    levy = LEVIES[scenario]

    def build(dataset):
        return Microsimulation(dataset=dataset, reform=reform_for(levy))

    whole = build(sample)
    names = decompose.leaf_variables(system, YEAR)
    expected = decompose.leaf_values(whole, YEAR, names)
    national = run_financing.NATIONAL_VARIABLES
    found = run_financing.household_rows(whole)
    rows = {entity: found[f"row_{entity}"] for entity in run_financing.ENTITIES}
    ids = {entity: found[f"{entity}_id"] for entity in run_financing.ENTITIES}
    assert np.any(expected["net_income"] != 0)
    for slices, striped in ((2, False), (3, True)):
        parts = SlicedYear(
            build,
            [*run_financing.REFORM_VARIABLES, *national, *names.values()],
            YEAR,
            sample,
            rows,
            ids,
            slices,
            striped,
        )
        got = decompose.leaf_values(parts, YEAR, names)
        assert set(got) == set(expected)
        for key, value in expected.items():
            np.testing.assert_allclose(got[key], value, rtol=1e-6, atol=0.01, err_msg=key)
        for name in national:
            assert run_financing.weighted_total(parts, name) == pytest.approx(
                run_financing.weighted_total(whole, name), rel=1e-7, abs=1.0
            ), name
