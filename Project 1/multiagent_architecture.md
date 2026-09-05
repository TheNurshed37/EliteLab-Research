# Architecture: Multi-Agent Verification for Acne/Eczema Severity Classification

## Research Questions
1. Does multi-agent verification improve severity classification accuracy over the CNN baseline?
2. How often does the Critic override the CNN's prediction (via the Analyst), and does it help or hurt?

---

## 1. Why This Architecture

The starting idea was "agentic AI for skin disease" using paid APIs (GPT-4o etc.) reasoning directly over images. Two constraints reshaped it:

- **No API budget** → ruled out paid LLM calls entirely. Replaced with **Qwen2.5-1.5B-Instruct**, a small open-source model run locally on Kaggle's free GPU via `transformers`. Zero cost, but a real model doing real reasoning (not hard-coded rules) — this is what keeps the "agentic" framing honest.
- **Tight deadline** → reused the already-trained MobileNetV3-Small model and test split from the earlier CNN work instead of retraining anything. The CNN's outputs became the *input* to a new verification layer on top, rather than starting from scratch.

The core idea: **don't replace the CNN, audit it.** Every image still gets classified by the CNN first. The agents only step in to double-check the CNN's own uncertain calls.

---

## 2. Pipeline Overview

```
                    Image
                      │
                      ▼
            ┌──────────────────┐
            │   CNN (Vision)    │   MobileNetV3-Small, already trained
            │  top-3 + probs    │
            └─────────┬─────────┘
                      │
        ┌─────────────┴─────────────┐
        │                           │
  top-1 prob ≥ 0.7            top-1 prob < 0.7
  (CNN confident, 583 imgs)   (CNN uncertain, 110 imgs)
        │                           │
        ▼                           ▼
   Final = CNN's              ┌──────────────┐
   own answer.                │   Analyst     │  Qwen reads CNN's top-3,
   No agents invoked.         │   (Qwen)      │  proposes a class from it
                               └──────┬───────┘
                                      │
                         ┌────────────┴────────────┐
                         │                          │
                 Analyst agrees              Analyst disagrees
                 with CNN top-1               with CNN top-1
                    (23 imgs)                    (87 imgs)
                         │                          │
                         ▼                          ▼
                  Final = CNN's                ┌──────────────┐
                  answer                       │    Critic     │  Qwen (2nd prompt/role)
                                                │   (Qwen)      │  independently judges:
                                                └──────┬───────┘  confirm CNN, or support
                                                       │          the Analyst's alternative
                                          ┌────────────┴────────────┐
                                          │                          │
                                  Critic confirms CNN         Critic supports
                                    (42 cases)                 alternative
                                          │                    (45 cases)
                                          ▼                          ▼
                                   Final = CNN's              Final = Analyst's
                                   answer                     suggested class
```

**Key design point:** Analyst and Critic are the *same* Qwen model, called twice with different system prompts/roles — not two different models. This is why we specifically checked whether the Critic was just parroting the Analyst's bias rather than genuinely verifying it (Section 5).

---

## 3. Component-by-Component: What and Why

### 3.1 Vision Agent (CNN) — reused, not rebuilt
The trained MobileNetV3-Small from the earlier ICCIT work. Outputs top-3 classes + probabilities per image. Stays completely unchanged — the agentic layer sits on top of it, never inside it.

### 3.2 Confidence Gate (top-1 prob ≥ 0.7)
**Why:** invoking an LLM on every image is slow and risks second-guessing answers the CNN already had right. The gate means agents only touch the ~16% of images (110/693) where the CNN itself wasn't confident — cheaper to run and more defensible than blanket verification.

### 3.3 Analyst Agent (Qwen, role 1)
Given the CNN's top-3 + probabilities (sorted), Qwen proposes which class it thinks is correct, in JSON: `{predicted_class, confidence, reasoning}`.

**Evidence features were tested and dropped.** We originally also fed the Analyst extracted visual evidence (redness score, lesion area %, color variance via OpenCV/HSV heuristics). Testing showed these didn't correlate with true severity — e.g. `lesion_area_pct` went 73%→67% from Mild→Severe Acne, backwards. Dropped entirely; the Analyst reasons only over the CNN's own probability distribution.

**The Analyst's self-reported confidence is not usable for gating.** In every one of ~90 tested disagreements, confidence stayed below ~0.47, never once exceeding 0.5 — even on disagreements that seemed reasonable. Gating solely on this number turns out to reject every override (see Single-Agent result, Section 6). So the Analyst's raw suggestion is passed forward regardless of its self-reported confidence; the **Critic**, not a confidence threshold, does the actual filtering.

### 3.4 Critic Agent (Qwen, role 2)
Only invoked when the Analyst disagrees with the CNN's top-1. Given the CNN's top-3, the Analyst's suggested alternative, and its reasoning, the Critic independently judges: `confirm_cnn` or `support_alternative`.

**Why a second pass instead of trusting the Analyst directly:** a single LLM pass isn't really "agentic" — it's a classifier with extra words. A second, differently-prompted pass explicitly told to scrutinize the first pass's reasoning (not rubber-stamp it) is what makes this genuine multi-agent verification.

### 3.5 Coordinator (logic, not a model)
Deterministic rule: `confirm_cnn` → final = CNN's answer. `support_alternative` → final = Analyst's suggested class. No third model call — code enforcing the Critic's decision consistently (see Section 5 for why this had to be enforced in code, not trusted from the model's own output).

---

## 4. What Didn't Work (and why keeping this is important)

| Attempt | Result | Why abandoned |
|---|---|---|
| Analyst + CV evidence features (redness, lesion area) | Evidence didn't correlate with true severity — sometimes ran backwards | Dropped evidence extraction; Analyst reasons on CNN probabilities alone |
| Analyst override, ungated | Accuracy dropped (43.4% vs 50% CNN-only on uncertain cases) | Ungated LLM opinions hurt more than they helped |
| Analyst override, confidence-gated (accept only if Qwen's own confidence ≥ 0.5) | Accuracy identical to baseline (565/693 both ways) — **verified bug-free** (0 rule mismatches on manual audit) | Gate rejected every single disagreement — Qwen's confidence never got that high, so the mechanism is a genuine no-op, not a hidden bug |
| Raw disagreement pattern check | Qwen disagreed 87/110 times, disproportionately toward one label (`Eczema_Severe`) | Real finding — token-level bias, not genuine differential reasoning, on its own. Motivated adding the Critic as a real second check |
| **Analyst + Critic (final)** | **Accuracy 81.53% → 82.25%, but not statistically significant (see Section 6)** | **Kept — this is the reported result** |

---

## 5. A Bug We Caught (worth explaining, not hiding)

The Critic's JSON output had two fields — `decision` (`confirm_cnn`/`support_alternative`) and `final_class` — that Qwen didn't always keep consistent. In 28 of 87 cases, the Critic said `decision: "confirm_cnn"` but wrote a *different* class into `final_class` anyway. The first version of the code trusted `final_class` directly, silently corrupting ~1/3 of the multi-agent results (giving a false 558/693 instead of the real 570/693).

**Fix:** derive `final_prediction` from `decision` alone in code, never trust the model's own `final_class` field. Validated afterward from both directions (does `support_alternative` ever leave the CNN's answer unchanged? Does `confirm_cnn` ever silently change it?) — both checks now return 0.

**We also separately audited the Single-Agent (confidence-gated) result**, since it shares the same "does the code follow its own rule" risk. A rule-conformance check confirmed 0 mismatches — every accept/reject decision matched the stated confidence rule exactly. Single-Agent's 565/693 is genuinely correct; it's identical to baseline because the rule itself never triggers, not because of a hidden bug.

This is a legitimate, citable limitation: **small local LLMs can produce internally inconsistent structured output**, and pipelines relying on them for decisions need to enforce consistency in code rather than trust the model's self-report end to end.

---

## 6. Final Results (with significance testing)

| Method | Accuracy | Correct / Total |
|---|---|---|
| CNN Baseline | 81.53% | 565 / 693 |
| Single-Agent (Analyst, confidence-gated) | 81.53% | 565 / 693 (no-op, verified bug-free) |
| **Multi-Agent (Analyst + Critic)** | **82.25%** | **570 / 693** |

**Critic behavior (RQ2):** invoked 87 times (only when Analyst disagreed with CNN)
- Overrode CNN: 45 times (52%) → 21 correct, 16 broke a previously-correct answer → **net +5**
- Confirmed CNN: 42 times (48%) → 25/42 correct (consistent with CNN's own accuracy on those cases)

**Statistical significance (McNemar's test, paired predictions, Baseline vs. Multi-Agent):**
- Baseline right → Multi-Agent wrong: 16
- Baseline wrong → Multi-Agent right: 21
- McNemar's statistic (continuity-corrected) = 0.4324, **p = 0.51**

**p = 0.51 means the improvement is NOT statistically significant** at this sample size. The +5 net images could plausibly be chance variation, not a reliable effect.

**Honest answer to RQ1:** Multi-agent verification produced a small, directionally positive accuracy improvement (81.53% → 82.25%), but this was not statistically significant (McNemar's p=0.51) — the finding should be reported as inconclusive, not as a confirmed improvement.

**Honest answer to RQ2:** The Critic overrode the CNN's prediction in 52% of the cases it was invoked for (45/87), and on balance this helped more than it hurt (21 vs. 16) — but the effective sample of disagreement cases (87) is small, limiting statistical power to detect whether this margin is real or noise.

---

## 7. Relation to Existing Work

The closest comparable paper (Roumeliotis et al., arXiv:2507.10571) uses a similar orchestrator-verification shape — an agent layer double-checking a vision classifier — but on apple leaf disease, using paid vision-language APIs (GPT-4o, Qwen-2.5-VL, o3-mini) with RAG-based reasoning, reporting large gains (48.1% → 85.6%).

**What's different and is the actual contribution here:** this work tests whether similar verification behavior is achievable with **zero API cost, no vision input to the LLM (text-only, reasoning over CNN probabilities alone), and no RAG** — a much more constrained, low-resource, reproducible variant. The result is smaller and statistically inconclusive rather than a strong positive — a genuinely different (and more cautious) finding, not a duplication of that paper's claims.

---

## 8. Publication Status

**Publishable** as an honest empirical/application study at an ICCIT-tier venue — but only with the significance caveat included as the headline framing, not the raw accuracy delta alone. The paper's strength is the iteration trail (Section 4) and the rigor of catching/fixing a real bug (Section 5) plus testing significance (Section 6) — not a claim of a proven strong effect.

**Correct framing for the abstract/conclusion:**
> *"We propose a free, local, text-only multi-agent verification pipeline for CNN severity classification. The pipeline produced a small, directionally positive but statistically inconclusive accuracy improvement (81.53% → 82.25%, McNemar's p=0.51), with the effect driven entirely by Critic Agent adjudication on CNN-uncertain cases. We report this alongside several ruled-out design alternatives (evidence-based reasoning, confidence-based gating) that did not work, and a data-consistency issue in LLM-generated structured output that required code-level correction."*

---

## 9. What to Tell Your Teammate in One Paragraph

*"We reused the trained CNN entirely — the agents don't replace it, they only double-check its uncertain predictions (top-1 confidence < 0.7, about 16% of the test set). A local, free LLM (Qwen2.5-1.5B) plays two roles: an Analyst that proposes an alternative when it disagrees with the CNN, and a Critic that independently judges whether that alternative is justified or whether the CNN should stand. We tried simpler designs first — visual evidence features (didn't correlate with severity, dropped), trusting the Analyst directly (hurt accuracy), and gating by the Analyst's own confidence (neutralized into a no-op, verified bug-free) — before landing on the Critic design, which produced 570/693 vs. 565/693 baseline. We ran McNemar's test on that difference and got p=0.51 — not statistically significant, so we're reporting it honestly as a small, inconclusive improvement, not a proven one. We also caught and fixed a real bug where the Critic's JSON output was internally inconsistent (confirm_cnn label but a different final_class), which is itself a citable limitation of using small local LLMs for structured decisions."*
