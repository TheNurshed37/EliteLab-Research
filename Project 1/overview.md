# Teammate Guide: Multi-Agent Verification for Skin Disease Severity Classification

Welcome — this document is a starting point to get you up to speed on the project without needing to read through every debugging step that got us here. Read this first, then dip into the other reference documents as needed.

---

## 1. What This Project Is, in One Paragraph

We already had a trained CNN (MobileNetV3-Small) that classifies acne/eczema severity from images, with ~82% accuracy. This project asks: **can we improve that accuracy by adding a free, local AI "verification" layer on top — without retraining the CNN, and without paying for any API?** We built a system where, whenever the CNN itself is unsure about an image, two extra AI passes (an "Analyst" and a "Critic") get a chance to review and possibly correct it. We tested this two ways: with a text-only AI reading just the CNN's confidence numbers, and with a vision-capable AI that can actually look at the image.

**The honest headline result: it didn't work.** The text-only version made basically no difference. The vision version made things *significantly worse*. This is a real, well-tested negative finding — not a failed project.

---

## 2. Research Questions

1. Does multi-agent verification improve severity classification accuracy over the CNN baseline?
2. How often does the Critic override the CNN's prediction, and does it help or hurt?

---

## 3. Key Terms (read this before anything else confuses you)

| Term | Meaning |
|---|---|
| **CNN / Baseline** | The already-trained MobileNetV3-Small model. Never modified in this project. |
| **Confidence gate** | A rule: only bother checking the CNN's answer with AI if the CNN's own top prediction is below 70% confident. ~15% of images (107/693) meet this. |
| **Analyst Agent** | An AI (Qwen2.5-1.5B-Instruct, or the VL version) that looks at the CNN's uncertain guess and proposes what it thinks the real answer is. |
| **Critic Agent** | The *same* AI, but given a different instruction: "don't just agree — check if the Analyst's suggestion is actually justified." Only runs when the Analyst disagrees with the CNN. |
| **Qwen2.5-1.5B-Instruct** | The free, local, text-only AI model used. Reads only numbers (the CNN's top-3 predictions), never the image. |
| **Qwen2.5-VL-3B-Instruct** | The free, local, vision-capable version. Can actually see the image. Loaded in 4-bit quantization due to GPU memory limits. |
| **McNemar's test** | A statistics test that tells us whether an accuracy difference between two methods is a real effect or could just be random chance. p < 0.05 = likely real; p > 0.05 = inconclusive. |

---

## 4. The Four Configurations We Tested (this is the whole experiment)

| # | Configuration | What it means |
|---|---|---|
| 1 | CNN Baseline | Just the CNN, no AI involved |
| 2 | Text-only, Analyst (gated) | AI reads numbers, but only accepted if the AI itself claims >50% confidence — turned out this never happened, so this = Baseline |
| 3 | Text-only, Analyst + Critic | AI reads numbers, second AI pass double-checks disagreements |
| 4 | Vision, Analyst + Critic | Same idea as #3, but AI can see the actual image |

---

## 5. Final Results (use these exact numbers — see Section 7 for why)

| Configuration | Accuracy | vs. Baseline | Statistically Significant? |
|---|---|---|---|
| CNN Baseline | 82.11% (569/693) | — | — |
| Text-only, Analyst (gated) | 82.11% (569/693) | 0.00 pp | No (no-op) |
| Text-only, Analyst + Critic | 81.96% (568/693) | −0.15 pp | No (p = 1.00) |
| Vision, Analyst (ungated) | 79.51% (551/693) | −2.60 pp | **Yes (p = 0.0122)** |
| Vision, Analyst + Critic | 79.94% (554/693) | −2.17 pp | **Yes (p = 0.0051)** |

**In plain words:** adding a text-only AI check made no real difference. Adding a vision AI check made things measurably *worse*, and we know why (see Section 6).

---

## 6. Why It Didn't Work — The Short Version

1. **The text-only AI only sees 2-3 numbers**, not the image. It can't add new information — it's just re-weighing the same signal the CNN already used. So even a "smart" AI here has a hard ceiling on how much it can help.

2. **The AI's own "confidence" scores are unreliable.** When Qwen said "I'm 40% sure," that number didn't actually track how often it was right. This is called poor **calibration** — a known issue with small AI models. It's why gating by confidence didn't work (the AI never claimed high confidence, so nothing got through).

3. **The vision AI's visual judgments were themselves often wrong.** When we let the Critic double-check the vision Analyst's disagreements, it broke 20 correct CNN answers while only fixing 5 — a 4-to-1 bad ratio. Both AI passes were looking at the same image and making the same kind of mistake, so a "second opinion" didn't help — it wasn't independent in the way that matters.

4. **We ran it multiple times and it never became a clear win.** Different training runs gave slightly different results, but never a reliable, repeatable improvement.

---

## 7. Important: We Went Through 3 CNN Retraining Runs — Use the Final One

Kaggle sessions got wiped twice during development (a known Kaggle quirk — restarting a session can reset saved files if you don't click "Save Version"). Each time, we had to retrain the CNN from scratch, which gives slightly different numbers each time (normal — training has some randomness). **The numbers in Section 5 above are from the final, saved notebook (`multiclass-skin-disease_Final_Result.ipynb`) — always use these, not any earlier numbers you might see mentioned in old notes or chat history.**

**Lesson learned, worth remembering:** always click "Save Version" on Kaggle after any expensive step (training, generating results) — don't just leave it in the live session.

---

## 8. Reference Documents Available

| Document | What's in it | When to read it |
|---|---|---|
| `multiagent_architecture.md` | Full pipeline breakdown, every design decision explained, what was tried and abandoned | If you need to understand *why* the pipeline is built this specific way |
| `methodology_results_draft.md` | Ready-to-adapt Methodology and Results sections, written in paper register | When you're ready to actually write the paper — copy/edit from here |
| `architecture_diagram.png` / `.pdf` | The pipeline flowchart, ready to embed directly in the paper | For the paper's Methodology figure |
| This document | Orientation / onboarding | Read first |

---

