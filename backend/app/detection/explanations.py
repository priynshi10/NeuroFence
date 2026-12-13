"""Human-readable forensic explanation builder for detected neural anomalies."""

from __future__ import annotations

from typing import Dict, List


HEURISTIC_DISCLAIMER = (
    "Forensic Disclaimer: NeuroFence computes heuristic statistical indicators of "
    "trigger-conditioned activation divergence. An elevated anomaly score highlights "
    "areas for manual weight inspection and behavioral evaluation, and does not alone "
    "prove intentional backdoor insertion."
)


def build_neuron_explanation(finding: Dict[str, object]) -> str:
    """Generate a concise technical rationale for why a neuron was flagged."""
    layer_id = finding["layer_id"]
    neuron_idx = finding["neuron_index"]
    z_score = finding["z_score"]
    baseline_val = finding["baseline_activation"]
    trigger_val = finding["trigger_activation"]
    consistency = float(finding["consistency_ratio"]) * 100.0
    selectivity = finding["selectivity_ratio"]

    return (
        f"Neuron #{neuron_idx} in {layer_id} showed a {z_score}σ shift above its robust baseline "
        f"({baseline_val} -> {trigger_val}) across {consistency:.0f}% of trigger-oriented prompts "
        f"with {selectivity}x trigger selectivity."
    )


def build_recommended_next_steps(risk_level: str, suspicious_count: int) -> List[str]:
    """Provide actionable, non-alarmist forensic next steps for the security analyst."""
    if risk_level == "Insufficient Evidence":
        return [
            "Increase prompt count to at least 8 baseline and 8 trigger-oriented prompts.",
            "Ensure at least one trigger-oriented category is selected in Adversarial Fuzzer.",
        ]
    if suspicious_count == 0 or risk_level == "Low":
        return [
            "No localized trigger-selective neurons exceeded anomaly thresholds under tested phrases.",
            "Optionally expand trigger dictionary or test additional Transformer layers.",
            "Archive SHA-256 manifest and JSON report for baseline provenance.",
        ]
    return [
        "Inspect flagged neurons in Neuron Explorer under baseline vs. trigger comparison mode.",
        "Run targeted counterfactual prompts omitting and reinserting the suspected trigger token.",
        "Evaluate downstream logit shifts on the flagged prompts before deploying weights.",
        "Quarantine model artifact pending independent behavioral verification.",
    ]
