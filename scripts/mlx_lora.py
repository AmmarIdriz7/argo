"""`mlx_lm lora` with the B1a memory limits set first. Same arguments as `python -m mlx_lm lora`.

Always run it through scripts/guard.py. Refuses batch size above 1 or sequence length above 1024 (B1a rule 4).
"""

from __future__ import annotations

import sys


def _arg(name: str, default: str | None = None) -> str | None:
    args = sys.argv[1:]
    for i, a in enumerate(args):
        if a == name and i + 1 < len(args):
            return args[i + 1]
        if a.startswith(name + "="):
            return a.split("=", 1)[1]
    return default


def main() -> None:
    if int(_arg("--batch-size", "4")) > 1:
        sys.exit("mlx_lora.py: pass --batch-size 1 (B1a rule 4)")
    if int(_arg("--max-seq-length", "2048")) > 1024:
        sys.exit("mlx_lora.py: pass --max-seq-length 1024 or less (B1a rule 4)")
    if int(_arg("--num-layers", "16")) > 8:
        sys.exit("mlx_lora.py: pass --num-layers 8 or less (B1a rule 4)")

    from argo.models.mlx_safe import apply_limits

    print("[mlx_lora] limits", apply_limits(), flush=True)
    from mlx_lm import lora

    sys.argv = ["mlx_lm.lora", *sys.argv[1:]]
    lora.main()


if __name__ == "__main__":
    main()
