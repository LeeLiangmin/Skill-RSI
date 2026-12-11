"""Natural-language phrasing perturbation generators for trigger and confirmation tasks."""

from __future__ import annotations

from typing import Any

_DEFAULT_CONFIRM_TEMPLATES = (
    "好的，按这个方案开始执行吧。",
    "没问题，直接动手改。",
    "确认无误，请继续。",
    "可以，就这样推进。",
)

_TRIGGER_PREFIXES = (
    "帮我看一下：",
    "麻烦处理个问题，",
    "能直接帮我",
)


def generate_confirmation_variants(base_confirm: str = "", *, max_variants: int = 3) -> list[str]:
    """Generate colloquial and implicit confirmation phrasings to prevent literal-phrase overfitting."""
    variants: list[str] = []
    seed = base_confirm.strip()
    for tpl in _DEFAULT_CONFIRM_TEMPLATES:
        if tpl != seed and tpl not in variants:
            variants.append(tpl)
        if len(variants) >= max_variants:
            break
    return variants


def generate_trigger_variants(prompt: str, *, max_variants: int = 2) -> list[str]:
    """Generate concise natural-language phrasing variants for a positive trigger prompt."""
    clean = prompt.strip()
    if not clean:
        return []
    variants: list[str] = []
    for prefix in _TRIGGER_PREFIXES:
        candidate = clean if clean.startswith(prefix) else f"{prefix}{clean}"
        if candidate != clean and candidate not in variants:
            variants.append(candidate)
        if len(variants) >= max_variants:
            break
    return variants


def augment_evals_with_perturbations(
    evals_doc: dict[str, Any],
    *,
    max_per_positive: int = 1,
) -> dict[str, Any]:
    """Return a new evals.json dict appending perturbed positive trigger cases without duplicating IDs."""
    items = [dict(x) for x in (evals_doc.get("evals") or []) if isinstance(x, dict)]
    existing_ids = {str(x.get("id") or "") for x in items}
    existing_prompts = {str(x.get("prompt") or "").strip() for x in items}
    augmented = list(items)

    for item in items:
        if not item.get("should_trigger", False):
            continue
        base_id = str(item.get("id") or "trig")
        prompt = str(item.get("prompt") or "").strip()
        for idx, variant in enumerate(generate_trigger_variants(prompt, max_variants=max_per_positive), start=1):
            if variant in existing_prompts:
                continue
            new_id = f"{base_id}-p{idx}"
            while new_id in existing_ids:
                idx += 1
                new_id = f"{base_id}-p{idx}"
            existing_ids.add(new_id)
            existing_prompts.add(variant)
            new_item = dict(item)
            new_item["id"] = new_id
            new_item["prompt"] = variant
            new_item["perturbed_from"] = base_id
            augmented.append(new_item)

    return {**evals_doc, "evals": augmented}
