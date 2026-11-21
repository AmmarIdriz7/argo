"""Memory limits for MLX (docs/NIGHT_RUN.md, B1a rule 1).

Call apply_limits() before loading any model. Then MLX fails with an error when it
needs more than the limit, instead of filling the laptop's 16 GB. The default limit
on this Mac is about 12.7 GB, which is how the first night run froze the laptop.

mlx-lm 0.32.2 raises the wired limit to the device's recommended size (11.8 GB here)
at the start of every LoRA run (tuner/trainer.py) and inside generate.wired_limit.
That would undo our 6 GB wired limit, so apply_limits() also replaces that helper in
mlx-lm with one that keeps our limit.
"""

from __future__ import annotations

GB = 1024**3

_PATCHED_MODULES = ("mlx_lm.utils", "mlx_lm.generate", "mlx_lm.tuner.trainer")


def _pin_wired_limit(wired_bytes: int) -> list[str]:
    """Make mlx-lm's maybe_set_recommended_wired_limit keep ``wired_bytes``. Returns patched modules."""
    import importlib

    import mlx.core as mx

    def keep_ours():
        return mx.set_wired_limit(wired_bytes)

    patched = []
    for name in _PATCHED_MODULES:
        try:
            mod = importlib.import_module(name)
        except ImportError:
            continue
        if hasattr(mod, "maybe_set_recommended_wired_limit"):
            mod.maybe_set_recommended_wired_limit = keep_ours
            patched.append(name)
    return patched


def apply_limits(memory_gb: float = 7.0, wired_gb: float = 6.0, cache_gb: float = 1.0) -> dict:
    import mlx.core as mx

    mx.set_memory_limit(int(memory_gb * GB))
    mx.set_wired_limit(int(wired_gb * GB))
    mx.set_cache_limit(int(cache_gb * GB))
    patched = _pin_wired_limit(int(wired_gb * GB))
    return {
        "memory_limit_gb": memory_gb,
        "wired_limit_gb": wired_gb,
        "cache_limit_gb": cache_gb,
        "wired_pinned_in": patched,
    }


def limits_from_config(cfg: dict) -> dict:
    m = cfg.get("memory", {})
    return apply_limits(m.get("mlx_memory_gb", 7.0), m.get("mlx_wired_gb", 6.0), m.get("mlx_cache_gb", 1.0))
