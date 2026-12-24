"""Run one simulation over the whole file in household slices.

A reform run over every household at once needed 45 GB of memory on
policyengine-us 2.247.2. policyengine-us's own ``calculate_chunked`` runs
whole-household slices one after another and puts the answers back in the
file's order. It stops if a formula that looks across households would run,
such as Medicaid's state-average costs or an income decile.

``SlicedYear`` holds one year's answers and gives them back the way a
simulation does, so the code that reads a simulation can read either.
"""

from __future__ import annotations

import numpy as np

from wish_ltss.decompose import check_adds_up


def slice_labels(households: int, slices: int, striped: bool = False) -> np.ndarray:
    """Each household's slice: runs of neighbours or, striped, every nth household.

    The two put different households together, so equal answers from both show
    that no household's answer depends on who shares its slice.
    """
    rows = np.arange(households)
    return rows % slices if striped else rows * slices // households


class SlicedYear:
    """One year's values for chosen variables, calculated slice by slice.

    ``rows`` maps an entity to each of its members' household row, and ``ids``
    maps it to their ids, both from a simulation of the whole file. ``labels``
    is each household's slice.
    """

    def __init__(self, make_simulation, variables, year, dataset, rows, ids, labels):
        from policyengine_us.system import system
        from policyengine_us.tools.calculate_chunked import calculate_chunked

        for name in variables:
            if name in system.variables:  # not one the reform adds
                check_adds_up(system.variables[name])
        self.year = year
        self.households = len(ids["household"])
        self.rows = rows
        self.tables = calculate_chunked(
            make_simulation,
            list(dict.fromkeys(variables)),
            year,
            int(labels.max()) + 1,
            dataset=dataset,
            household_chunks=labels,
        ).entities
        self.entity = {}
        for entity, table in self.tables.items():
            if not np.array_equal(table[f"{entity}_id"], ids[entity]):
                raise RuntimeError(f"the slices put {entity} rows in another order")
            for name in table.columns:
                self.entity.setdefault(name, entity)

    def annual(self, variable: str, map_to: str | None = None) -> np.ndarray:
        entity = self.entity[variable]
        values = self.tables[entity][variable].to_numpy().astype(np.float64)
        if map_to in (None, entity):
            return values
        return self.map_result(values, entity, map_to)

    def calculate(self, variable: str, period, map_to: str | None = None) -> np.ndarray:
        if str(period) != str(self.year):
            raise ValueError(f"these slices hold {self.year}, not {period}")
        return self.annual(variable, map_to)

    def map_result(self, values, source: str, target: str) -> np.ndarray:
        """Add an entity's values up to households. No other direction is needed."""
        if target != "household":
            raise ValueError("slices map to households only")
        return np.bincount(
            self.rows[source], weights=np.asarray(values, dtype=np.float64), minlength=self.households
        )
