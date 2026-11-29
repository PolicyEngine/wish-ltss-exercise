import os

os.environ.setdefault("HF_HUB_OFFLINE", "1")

from hypothesis import Phase, settings

# No explain phase: it re-runs failing examples with extra tracing, which is
# slow on simulations and adds nothing a minimal example doesn't show.
settings.register_profile(
    "simulations",
    deadline=None,
    max_examples=25,
    phases=[Phase.explicit, Phase.reuse, Phase.generate, Phase.target, Phase.shrink],
    derandomize=True,
)
settings.load_profile("simulations")
