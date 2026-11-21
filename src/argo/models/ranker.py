"""Rank option labels with one forward pass of a local MLX model.

The prompt is put into the chat template as one user message, the assistant
turn is started with ``Answer:``, and the model's next-token log-probability of
each label (`` A``, `` B``, ... with a leading space) is read. Labels are
returned best first. No text is generated.

Training data for LoRA uses the same shape (see ``training_example``), so the
token read here is exactly the token the adapter is trained to produce.

Optional (``reuse_prefix=True``): the KV cache of the previous prompt is trimmed
back to the longest common token prefix and only the new tokens are run. Off by
default: on 20 Nov it was slower (0.74x) for 1.5B-4bit with ~670-token prompts.

``MlxRanker`` calls ``argo.models.mlx_safe.apply_limits()`` before it loads the
model (B1a rule 1). Run any process that builds one through ``scripts/guard.py``.

This module never sees ground truth. It knows only prompt text and labels.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

DEFAULT_MODEL = "mlx-community/Qwen2.5-1.5B-Instruct-4bit"
ANSWER_PREFIX = "Answer:"
OPTION_LABELS = ("A", "B", "C", "D", "E", "F", "G", "H")
NO_SHIP_LABEL = "N"


@dataclass(frozen=True)
class RankPrompt:
    """Local stand-in for ``schemas.Prompt`` while the contract is being changed.

    ``text`` is the full user message. ``labels`` are the option labels shown in it.
    """

    text: str
    labels: tuple[str, ...]


def prompt_labels(prompt) -> list[str]:
    """Labels of a RankPrompt, or of anything with ``.options`` (dict or list)."""
    if hasattr(prompt, "labels"):
        return list(prompt.labels)
    return list(prompt.options)


def sort_labels(scores: dict[str, float], labels: list[str]) -> list[str]:
    """Labels best first by score. Ties keep the order in ``labels``. Missing or NaN scores go last."""

    def key(item):
        i, lab = item
        s = scores.get(lab, -math.inf)
        if s != s:  # NaN
            s = -math.inf
        return (-s, i)

    return [lab for _, lab in sorted(enumerate(labels), key=key)]


def check_labels(labels: list[str]) -> list[str]:
    """Labels as a list. Raises if empty, duplicated, or not a known option label (A..H, N)."""
    labels = list(labels)
    if not labels:
        raise ValueError("prompt has no labels")
    if len(set(labels)) != len(labels):
        raise ValueError(f"duplicate labels: {labels}")
    unknown = [lab for lab in labels if lab not in (*OPTION_LABELS, NO_SHIP_LABEL)]
    if unknown:
        raise ValueError(f"unknown labels: {unknown}")
    return labels


def is_full_ranking(order: list[str], labels: list[str]) -> bool:
    """True when ``order`` holds every label exactly once (a permutation)."""
    return len(order) == len(labels) and sorted(order) == sorted(labels)


def training_example(prompt_text: str, label: str) -> dict:
    """One line of mlx_lm.lora chat data that matches what ``MlxRanker`` reads."""
    return {
        "messages": [
            {"role": "user", "content": prompt_text},
            {"role": "assistant", "content": f"{ANSWER_PREFIX} {label}"},
        ]
    }


def _common_prefix_len(a: list[int], b: list[int]) -> int:
    n = min(len(a), len(b))
    i = 0
    while i < n and a[i] == b[i]:
        i += 1
    return i


class MlxRanker:
    """Ranker backed by mlx-lm. ``rank(prompt) -> labels``; ``score(prompt) -> {label: logprob}``."""

    def __init__(self, model: str = DEFAULT_MODEL, adapter_path: str | None = None, reuse_prefix: bool = False):
        from argo.models.mlx_safe import apply_limits

        # B1a rule 1: memory limits before anything loads. Also stops mlx-lm from raising the wired limit.
        self.limits = apply_limits()
        from mlx_lm import load

        self.name = model.split("/")[-1] + (f"+{adapter_path}" if adapter_path else "")
        self.model, self.tokenizer = load(model, adapter_path=str(adapter_path) if adapter_path else None)
        self.model_id = model
        self.adapter_path = str(adapter_path) if adapter_path else None
        self.reuse_prefix = reuse_prefix
        self._cache = None
        self._cached_tokens: list[int] = []
        self._label_ids: dict[str, int] = {}
        self.last_prompt_tokens = 0
        self.last_new_tokens = 0

    # -- adapters -----------------------------------------------------------

    def load_adapter_weights(self, adapter_path) -> None:
        """Swap in another adapter with the same LoRA shape (e.g. a checkpoint of the same training run) without
        loading the base model again. The ranker must have been built with an adapter_path."""
        from pathlib import Path

        if self.adapter_path is None:
            raise ValueError("load_adapter_weights needs a ranker built with adapter_path")
        self.model.load_weights(str(Path(adapter_path) / "adapters.safetensors"), strict=False)
        self.model.eval()
        self.adapter_path = str(adapter_path)
        self.name = self.model_id.split("/")[-1] + f"+{adapter_path}"
        self._cache = None
        self._cached_tokens = []

    def close(self) -> None:
        """Drop the model so that a training child process gets the memory (B1a). Unusable afterwards."""
        import gc

        import mlx.core as mx

        self.model = None
        self._cache = None
        gc.collect()
        mx.clear_cache()

    # -- tokens -------------------------------------------------------------

    def encode(self, text: str) -> list[int]:
        """Token ids of the chat-templated prompt, ending right after ``Answer:``."""
        msgs = [{"role": "user", "content": text}]
        s = self.tokenizer.apply_chat_template(msgs, add_generation_prompt=True, tokenize=False)
        return self.tokenizer.encode(s + ANSWER_PREFIX)

    def label_token_id(self, label: str) -> int:
        """The single token id for `` <label>`` after ``Answer:``. Raises if it is not one token."""
        if label not in self._label_ids:
            probe = self.encode("x")
            ids = self.tokenizer.encode(
                self.tokenizer.apply_chat_template(
                    [{"role": "user", "content": "x"}], add_generation_prompt=True, tokenize=False
                )
                + ANSWER_PREFIX
                + " "
                + label
            )
            if ids[: len(probe)] != probe or len(ids) != len(probe) + 1:
                raise ValueError(f"label {label!r} is not a single token after {ANSWER_PREFIX!r}")
            self._label_ids[label] = ids[-1]
        return self._label_ids[label]

    # -- scoring ------------------------------------------------------------

    def _last_logits(self, tokens: list[int]):
        import mlx.core as mx
        from mlx_lm.models.cache import make_prompt_cache, trim_prompt_cache

        keep = _common_prefix_len(self._cached_tokens, tokens) if self.reuse_prefix and self._cache else 0
        keep = min(keep, len(tokens) - 1)  # always run at least one token
        if self._cache is None or keep == 0:
            self._cache = make_prompt_cache(self.model)
            self._cached_tokens = []
            keep = 0
        else:
            trim_prompt_cache(self._cache, len(self._cached_tokens) - keep)
        new = tokens[keep:]
        logits = self.model(mx.array(new)[None], cache=self._cache)
        self._cached_tokens = list(tokens)
        self.last_prompt_tokens = len(tokens)
        self.last_new_tokens = len(new)
        last = logits[0, -1].astype(mx.float32)
        return last - mx.logsumexp(last)  # log-probabilities over the whole vocabulary

    def score(self, prompt) -> dict[str, float]:
        labels = check_labels(prompt_labels(prompt))
        ids = [self.label_token_id(lab) for lab in labels]
        logp = self._last_logits(self.encode(prompt.text))
        vals = logp[ids].tolist()
        return dict(zip(labels, vals, strict=True))

    def rank_with_scores(self, prompt) -> tuple[list[str], dict[str, float]]:
        scores = self.score(prompt)
        return sort_labels(scores, prompt_labels(prompt)), scores

    def rank(self, prompt) -> list[str]:
        return self.rank_with_scores(prompt)[0]
