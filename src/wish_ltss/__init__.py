"""WISH Act financing scenarios and Medicaid LTSS household examples."""


def arr(values):
    """A float or bool array from a MicroSeries or a plain array."""
    import numpy as np

    return np.asarray(getattr(values, "values", values))
