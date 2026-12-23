"""Split the change in household net income into its leaves.

At the pinned commit, household_net_income adds household_market_income,
household_benefits and household_refundable_tax_credits, and subtracts
household_tax_before_refundable_credits and household_health_costs. Each of
those is a list of variables (some from parameters, some in code). This
module walks that tree to its leaves, so the change in each leaf is
measured, and the caller checks that the leaves sum to the total.

Reported groups:

- ``wages``: the change in employment income, which under these reforms is
  the employer-incidence module's wage pass-through.
- ``employee_surcharge`` and ``self_employment_surcharge``: the new levy
  (computed by ``scenarios.surcharge``), split out of the employee Medicare
  and self-employment Medicare leaves.
- ``existing_payroll_taxes``: every other change in employee and
  self-employment payroll taxes, mostly existing taxes on the lower wages.
- ``federal_income_tax``: income_tax_before_refundable_credits, plus
  dependents' tax on their own returns (dependent_income_tax), less
  income_tax_refundable_credits_in_force: federal income tax after
  refundable credits (so EITC and refundable CTC count here). The premium
  tax credit is reported on its own.
- ``state_local_income_tax``: state and local taxes before refundable
  credits, less their refundable credits.
- one entry per benefit program, and any other market-income leaf.
"""

from __future__ import annotations

import numpy as np

from wish_ltss import arr

EMPLOYEE_PAYROLL = [
    "employee_social_security_tax",
    "employee_medicare_tax",
    "additional_medicare_tax",
    "employee_state_payroll_tax",
]
SELF_EMPLOYMENT = [
    "self_employment_social_security_tax",
    "self_employment_medicare_tax",
]
FEDERAL_INCOME_TAX_BEFORE = [
    "income_tax_before_refundable_credits",
    "dependent_income_tax",
    "flat_tax",
]
FEDERAL_REFUNDABLE = ["income_tax_refundable_credits_in_force"]
PREMIUM_TAX_CREDIT = ["premium_tax_credit_in_force"]
STATE_LOCAL_BEFORE = [
    "household_state_tax_before_refundable_credits",
    "local_income_tax_before_refundable_credits",
    "local_occupational_tax",
]
STATE_LOCAL_REFUNDABLE = [
    "household_refundable_state_tax_credits",
    "household_refundable_local_tax_credits",
]


def _as_list(spec, parameters):
    if isinstance(spec, str):
        node = parameters
        for part in spec.split("."):
            node = getattr(node, part)
        return list(node)
    return list(spec)


def check_adds_up(variable) -> None:
    """Fail if a variable's year isn't the sum of its months.

    Asked for a year, the engine adds up a monthly flow but takes a monthly
    stock's last month.
    """
    if variable.definition_period == "month" and variable.quantity_type != "flow":
        raise RuntimeError(f"{variable.name} is a monthly stock, so its year isn't the sum of its months")


def annual(sim, variable, period, map_to=None):
    """A variable's value for a year as a float64 array.

    The engine adds up a monthly variable's months. A ``SlicedYear`` does the
    same, so a whole run and a sliced one round in the same places and a
    household the reform doesn't touch shows no change.
    """
    if hasattr(sim, "annual"):  # a SlicedYear, which holds the year already
        return sim.annual(variable, map_to)
    definition = sim.tax_benefit_system.get_variable(variable)
    check_adds_up(definition)
    values = arr(sim.calculate(variable, period)).astype(np.float64)
    if map_to in (None, definition.entity.key):
        return values
    return np.asarray(sim.map_result(values, definition.entity.key, map_to), dtype=np.float64)


def check_tree(system, period) -> None:
    """Fail if the pinned tree this module assumes has changed."""
    from policyengine_us.variables.gov.irs.tax.payroll.employee_payroll_tax import (
        EMPLOYEE_PAYROLL_TAX_COMPONENTS,
    )

    if list(EMPLOYEE_PAYROLL_TAX_COMPONENTS) != EMPLOYEE_PAYROLL:
        raise RuntimeError(
            f"employee payroll tax components changed: {EMPLOYEE_PAYROLL_TAX_COMPONENTS}"
        )
    expected = {
        "household_net_income": (
            [
                "household_market_income",
                "household_benefits",
                "household_refundable_tax_credits",
            ],
            ["household_tax_before_refundable_credits", "household_health_costs"],
        ),
        "household_tax_before_refundable_credits": (
            [
                "employee_payroll_tax",
                "self_employment_tax",
                "income_tax_before_refundable_credits",
                "dependent_income_tax",
                "flat_tax",
                "household_state_tax_before_refundable_credits",
                "local_income_tax_before_refundable_credits",
                "local_occupational_tax",
            ],
            None,
        ),
        "household_refundable_tax_credits": (
            [
                "income_tax_refundable_credits_in_force",
                "premium_tax_credit_in_force",
                "household_refundable_state_tax_credits",
                "household_refundable_local_tax_credits",
            ],
            None,
        ),
    }
    for name, (adds, subtracts) in expected.items():
        variable = system.get_variable(name)
        if list(variable.adds) != adds:
            raise RuntimeError(f"{name} adds changed: {variable.adds}")
        if subtracts is not None and list(variable.subtracts or []) != subtracts:
            raise RuntimeError(f"{name} subtracts changed: {variable.subtracts}")
    parameters = system.parameters(str(period))
    if parameters.gov.hud.abolition:
        raise RuntimeError("HUD abolition changes household_benefits' list")
    flat = parameters.gov.contrib.ubi_center.flat_tax
    if flat.abolish_payroll_tax or flat.abolish_self_emp_tax:
        raise RuntimeError("a payroll-tax abolition switch is on")


def leaves(system, period) -> dict[str, list[str]]:
    """Leaf variables by top-level node, at ``period``."""
    parameters = system.parameters(str(period))
    market = system.get_variable("household_market_income").adds
    return {
        "market": _as_list(market, parameters),
        "benefits": list(parameters.gov.household.household_benefits),
        "health_costs": ["household_health_costs"],
    }


def leaf_variables(system, period) -> dict[str, str]:
    """The variable behind each key of ``leaf_values``."""
    tree = leaves(system, period)
    names = {f"market:{name}": name for name in tree["market"]}
    names |= {f"benefit:{name}": name for name in tree["benefits"]}
    for name in FEDERAL_REFUNDABLE + PREMIUM_TAX_CREDIT + STATE_LOCAL_REFUNDABLE:
        names[f"refundable:{name}"] = name
    for name in EMPLOYEE_PAYROLL + SELF_EMPLOYMENT + FEDERAL_INCOME_TAX_BEFORE + STATE_LOCAL_BEFORE:
        names[f"tax:{name}"] = name
    names["health_costs"] = "household_health_costs"
    names["net_income"] = "household_net_income"
    return names


def leaf_values(sim, period, names=None) -> dict[str, np.ndarray]:
    """Each leaf's annual value by household, plus household net income.

    Values are as the variables define them (taxes positive); signs are set
    in ``household_changes``. Computing one simulation's values at a time
    lets a caller drop that simulation's computed arrays before the next.
    ``names`` is ``leaf_variables``'s answer, for a ``SlicedYear``, which has
    no tax system of its own.
    """
    names = names or leaf_variables(sim.tax_benefit_system, period)
    return {key: annual(sim, name, period, "household") for key, name in names.items()}


def household_changes(reform_values, baseline_values, levy_surcharge_household):
    """Change in each leaf by household, plus the grouped terms.

    ``reform_values`` and ``baseline_values`` come from ``leaf_values``.
    ``levy_surcharge_household`` maps "employee" and "self_employment" to
    household-level arrays of the new levy (the employer side doesn't enter
    household income directly; it reaches it through wages).

    Returns (leaf_changes, groups), both dicts of household-level arrays.
    Signs follow household net income: a positive value raises it.
    """
    if set(reform_values) != set(baseline_values):
        raise RuntimeError("reform and baseline leaf lists differ")
    leaf = {}
    for key, reform in reform_values.items():
        change = reform - baseline_values[key]
        leaf[key] = -change if key.startswith("tax:") or key == "health_costs" else change
    market = [k[len("market:"):] for k in leaf if k.startswith("market:")]
    benefits = [k for k in leaf if k.startswith("benefit:")]
    total = leaf["net_income"]

    employee_surcharge = levy_surcharge_household["employee"]
    se_surcharge = levy_surcharge_household["self_employment"]
    payroll_change = sum(leaf[f"tax:{n}"] for n in EMPLOYEE_PAYROLL + SELF_EMPLOYMENT)
    groups = {
        "wages": leaf["market:employment_income"],
        "employee_surcharge": -employee_surcharge,
        "self_employment_surcharge": -se_surcharge,
        "existing_payroll_taxes": payroll_change + employee_surcharge + se_surcharge,
        "federal_income_tax": sum(
            leaf[f"tax:{n}"] for n in FEDERAL_INCOME_TAX_BEFORE
        )
        + leaf["refundable:income_tax_refundable_credits_in_force"],
        "premium_tax_credit": leaf["refundable:premium_tax_credit_in_force"],
        "state_local_income_tax": sum(leaf[f"tax:{n}"] for n in STATE_LOCAL_BEFORE)
        + sum(leaf[f"refundable:{n}"] for n in STATE_LOCAL_REFUNDABLE),
        "other_market_income": sum(
            leaf[f"market:{n}"] for n in market if n != "employment_income"
        ),
        "benefits": sum(leaf[k] for k in benefits),
        "health_costs": leaf["health_costs"],
    }
    groups["net_income"] = total
    groups["unexplained"] = total - sum(
        value for key, value in groups.items() if key != "net_income"
    )
    return leaf, groups
