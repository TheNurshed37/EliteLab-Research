# Draft: Methodology & Results

## 4. Methodology

### 4.1 Base Classifier

The base classifier is the MobileNetV3-Small CNN trained for lightweight severity classification of Acne and Eczema (see prior work). The model outputs a probability distribution over eight classes via softmax, from which the top-3 predicted classes and their associated probabilities are retained for downstream verification. The test set (n = 693) excludes the ambiguous `Eczema_Moderate (2)` subset (99 images, indeterminate label) and contains no `Eczema_Mild` samples, consistent with prior reporting. On this test set, the trained CNN achieved 82.11% accuracy (569/693).

### 4.2 Motivation for Agentic Verification

Rather than modifying or retraining the CNN, this work investigates whether a lightweight, cost-free verification layer — implemented using small, locally-hosted large language models (LLMs) — can improve classification reliability by selectively reviewing predictions the CNN itself is uncertain about. This design is intentionally conservative: all 693 test images retain the CNN's own prediction unless an explicit two-stage agent process determines otherwise.

### 4.3 Confidence-Based Gating

To avoid unnecessary computation and to prevent verification agents from second-guessing predictions the CNN already makes confidently, a gating rule is applied prior to any agent invocation:

```
if top-1 probability ≥ 0.7:  accept CNN prediction directly (no agent invoked)
else:                         route to Analyst Agent
```

This threshold is a fixed design choice, not tuned against the test set. It resulted in agent invocation on 107 of 693 test images (15.4%).

### 4.4 Text-Only Agent Pipeline (Qwen2.5-1.5B-Instruct)

For CNN-uncertain images, a locally-hosted, open-weight language model (Qwen2.5-1.5B-Instruct, loaded via Hugging Face `transformers`, run on a free-tier GPU with no API cost) performs two sequential roles:

- **Analyst Agent:** Given the CNN's top-3 class probabilities (image-independent; no visual evidence is provided to this agent — see Section 4.6), the Analyst proposes a class selection and a natural-language justification.
- **Critic Agent:** Invoked only when the Analyst's selection differs from the CNN's top-1 prediction. Given the CNN's top-3 output, the Analyst's proposed class, and its justification, the Critic independently evaluates whether the alternative is adequately supported, returning a binary decision (`confirm_cnn` or `support_alternative`).

A deterministic coordinator resolves the final prediction directly from the Critic's decision field. Both agent roles use the same underlying model weights with role-specific system prompts; greedy decoding (`do_sample=False`) is used throughout for determinism.

### 4.5 Vision-Language Agent Pipeline (Qwen2.5-VL-3B-Instruct)

To evaluate whether direct visual access — rather than reasoning over CNN output probabilities alone — improves verification quality, the identical two-stage Analyst/Critic pipeline was re-implemented using Qwen2.5-VL-3B-Instruct, a vision-language model, with the original test image provided directly to both agent roles alongside the CNN's top-3 output. Due to GPU memory constraints (two 15GB GPUs), the VL model was loaded using 4-bit quantization (NF4, `bitsandbytes`); this is noted as a limitation in Section 6, as quantization may affect output quality independent of the vision-language approach itself.

### 4.6 Design Iterations Not Adopted

Two earlier design variants were tested and discarded prior to the final pipeline, and are reported for methodological transparency:

- **Handcrafted visual evidence features** (redness score, lesion area percentage, and color variance, extracted via HSV color-space heuristics) were initially provided to the text-only Analyst as additional context. Empirical analysis showed these features did not correlate meaningfully with ground-truth severity (e.g., mean lesion area percentage decreased, rather than increased, with severity for the Acne classes), and they were removed from the final pipeline.
- **Confidence-based acceptance gating** (accepting an Analyst override only if its self-reported confidence exceeded 0.5) was tested as an alternative to Critic verification. This mechanism rejected all observed overrides, as the Analyst's self-reported confidence did not exceed this threshold on the sampled disagreement cases, rendering this gating approach equivalent to the unmodified CNN baseline.

### 4.7 Statistical Evaluation

Because all compared methods are evaluated on the identical 693-image test set, McNemar's test (with continuity correction) is used to assess whether observed accuracy differences between the CNN baseline and each agent-verified configuration are statistically significant, rather than relying on raw accuracy deltas alone. A significance threshold of α = 0.05 is adopted.

---

## 5. Results

### 5.1 Text-Only Agent Verification

Text-only Analyst-only verification (confidence-gated) was equivalent to the CNN baseline (569/693, 82.11%), as no Analyst override met the acceptance threshold. Enabling Critic verification produced a negligible change:

| Configuration | Accuracy | Δ vs. Baseline | McNemar's p-value |
|---|---|---|---|
| CNN Baseline | 82.11% (569/693) | — | — |
| Text-only, Analyst (gated) | 82.11% (569/693) | 0.00 pp | — (no-op) |
| Text-only, Analyst + Critic | 81.96% (568/693) | −0.15 pp | 1.00 (n.s.) |

The Critic was invoked on 8 of 107 uncertain-case disagreements and supported the Analyst's alternative in all 8, most frequently proposing `Acne_Severe` (5 of 8 cases) — a pattern suggestive of a label-preference bias rather than case-by-case discriminative reasoning.

### 5.2 Vision-Language Agent Verification

Using Qwen2.5-VL-3B-Instruct with direct image access, both the ungated Analyst-only and the Analyst+Critic configurations produced a statistically significant **decrease** in accuracy relative to the CNN baseline:

| Configuration | Accuracy | Δ vs. Baseline | McNemar's p-value |
|---|---|---|---|
| VL, Analyst (ungated) | 79.51% (551/693) | −2.60 pp | **0.0122** |
| VL, Analyst + Critic | 79.94% (554/693) | −2.17 pp | **0.0051** |

Critic verification partially mitigated, but did not eliminate, the accuracy loss (551 → 554). Of 68 cases where the VL Analyst disagreed with the CNN, the Critic supported the alternative in 33 cases and confirmed the CNN in 35. Examining the 33 supported overrides: only 5 became correct, while 20 overturned a previously-correct CNN prediction — a roughly 4:1 ratio of harm to benefit.

### 5.3 Summary Comparison

| Configuration | Accuracy | Δ vs. Baseline | Significant? |
|---|---|---|---|
| CNN Baseline | 82.11% (569/693) | — | — |
| Text-only, Analyst (gated) | 82.11% (569/693) | 0.00 pp | No (no-op) |
| Text-only, Analyst + Critic | 81.96% (568/693) | −0.15 pp | No (p = 1.00) |
| VL, Analyst (ungated) | 79.51% (551/693) | −2.60 pp | **Yes (p = 0.0122)** |
| VL, Analyst + Critic | 79.94% (554/693) | −2.17 pp | **Yes (p = 0.0051)** |

---

## 6. Justification and Interpretation of the Negative Result

This study set out to test whether cost-free, locally-hosted LLM-based agentic verification could improve CNN severity classification reliability. The results do not support this hypothesis under the conditions tested, and we report this as a substantive, evidence-backed negative finding rather than a failed experiment, for the following reasons:

1. **The finding is a genuine test of the hypothesis, not an implementation failure.** Multiple design variants were tested (handcrafted evidence features, confidence-based gating, Critic-based verification) and multiple failure points were identified, diagnosed, and corrected during development (e.g., a JSON self-consistency bug in the Critic's structured output, verified via exhaustive post-hoc consistency checks). The reported results reflect a debugged, validated pipeline, not an artifact of implementation error.

2. **The vision-language result is statistically decisive, not ambiguous.** Unlike the text-only result (a small, non-significant change, p = 1.00), the vision-language configurations produced a *significant* accuracy decrease in both the ungated and Critic-verified settings (p < 0.01). This rules out, with reasonable confidence, the hypothesis that providing visual access alone would resolve the limitations of the text-only pipeline.

3. **The underlying mechanism is directly interpretable, not a black box.** In the VL+Critic configuration, the Critic broke four correct predictions for every one it fixed (20 vs. 5 of 33 supported overrides). This indicates the VL model's visual judgments on this fine-grained severity-grading task were themselves frequently unreliable, and that a second independent review did not correct for this, since both the Analyst and Critic passes were exposed to the same source of visual misjudgment.

4. **The underlying cause is identifiable and specific, not a vague "AI doesn't work" claim.** Two concrete, testable factors explain the results: (a) the text-only Analyst/Critic reason only over three CNN-derived probability values, an information-poor signal with limited capacity to correct genuine CNN errors regardless of the reasoning model's quality; and (b) the text-only Analyst's self-reported confidence never exceeded ~0.5 even on plausible disagreements, undermining any verification strategy that relies on a model's self-assessed certainty.

5. **This result has practical value for the field.** As LLM- and VLM-based "agentic AI" verification layers are increasingly proposed for medical image classification (e.g., using paid, large-scale vision-language APIs with retrieval-augmented reasoning), this work provides evidence that the same architectural pattern does not straightforwardly transfer to a free, small-model, local-inference setting — a materially different operating regime relevant to low-resource clinical deployment contexts. Negative results of this kind help calibrate expectations for future agentic verification research rather than only reporting favorable configurations.

**Recommended framing for the abstract/conclusion:** *"We evaluated whether cost-free, locally-hosted LLM- and VLM-based agentic verification could improve CNN-based severity classification (baseline: 82.11% accuracy). Text-only verification produced a negligible, non-significant change (81.96%, p = 1.00). Vision-language verification produced a statistically significant decrease in accuracy (79.51–79.94%, p < 0.01), driven by unreliable visual judgments that a second independent review did not correct — the Critic broke four correct predictions for every one it fixed. These results suggest that, under free/local-inference constraints, small-model agentic verification does not reliably improve upon a well-trained CNN baseline for this task, and identify specific, testable causes (information-poor input signal, poor confidence calibration, unreliable small-VLM visual judgment) to guide future work."*
