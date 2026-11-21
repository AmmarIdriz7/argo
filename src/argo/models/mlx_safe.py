"""Memory limits for MLX (docs/NIGHT_RUN.md, B1a rule 1).

Call apply_limits() before loading any model. Then MLX fails with an error when it
needs more than the limit, instead of filling the laptop's 16 GB. The default limit
on this Mac is about 12.7 GB, which is how the first night run froze the laptop.
"""

from __future__ import annotations

GB = 1024**3


def apply_limits(memory_gb: float = 7.0, wired_gb: float = 6.0, cache_gb: float = 1.0) -> dict:
    import mlx.core as mx

    mx.set_memory_limit(int(memory_gb * GB))
    mx.set_wired_limit(int(wired_gb * GB))
    mx.set_cache_limit(int(cache_gb * GB))
    return {"memory_limit_gb": memory_gb, "wired_limit_gb": wired_gb, "cache_limit_gb": cache_gb}


def limits_from_config(cfg: dict) -> dict:
    m = cfg.get("memory", {})
    return apply_limits(m.get("mlx_memory_gb", 7.0), m.get("mlx_wired_gb", 6.0), m.get("mlx_cache_gb", 1.0))
