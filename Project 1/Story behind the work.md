# Theory Behind the Work — Defense Prep Guide

This explains the *why* behind every decision, in plain language, so you can answer "why did you do X" for any part of this project.

---

## 1. The Big Picture (analogy first)

Imagine a **junior doctor (the CNN)** looking at skin photos and writing a diagnosis. Most of the time they're confident and usually right. But sometimes they're unsure — two conditions look similar, and they're basically guessing between two options.

Your system's idea: **only bring in a second opinion when the junior doctor is already unsure.** You don't want a second opinion on every single case — that wastes time and might even second-guess correct answers. You want it exactly where it's needed.

That's the whole philosophy. Everything else is implementation detail around this one idea.

---

## 2. Why does the CNN have a "confidence" number at all?

The CNN doesn't just output a class name — it outputs a **probability for every possible class**, and they all add up to 100%. This comes from a math function called **softmax**, which turns raw numbers into percentages that sum to 1.

Example output for one image:
```
Acne_Mild: 92%
Acne_Moderate: 6%
Acne_Severe: 2%
```

Here the CNN is very confident (92%) — it's basically saying "I'm sure this is Acne_Mild."

But sometimes:
```
Acne_Mild: 48%
Acne_Moderate: 45%
Acne_Severe: 7%
```

Here it's almost a coin flip between Mild and Moderate. The CNN is genuinely unsure. **This second case is exactly what your agents are for.**

---

## 3. Why the 0.7 threshold?

You picked: "if the top prediction is below 70%, treat it as uncertain."

**Why not check every image?** Two reasons:
1. **Speed/cost** — running the LLM on all 693 images takes much longer than only running it on the ~110 uncertain ones.
2. **Risk** — if you let the LLM re-judge cases the CNN was already confident and correct about, you risk it accidentally overturning good answers, which is what actually happened in your *ungated* experiment (accuracy dropped when nothing was gated).

0.7 is a reasonable, defensible cutoff — not "magic," just a common-sense line for "clearly confident" vs "genuinely unsure." If your mentor asks "why 0.7 and not 0.6 or 0.8" — the honest answer is: it's a design choice, not something you optimized/tuned against the test set (which would actually be a mistake — tuning a threshold using the same data you evaluate on is a form of cheating called **data leakage**, or more specifically here, "threshold overfitting").

---

## 4. What does "agentic AI" actually mean, in theory?

A classic ML model (like your CNN) is a **single function**: image goes in, one answer comes out. It cannot reconsider, argue with itself, or explain its reasoning in steps.

An **"agent"** built from an LLM is different because the LLM can:
- Read information (like the CNN's predictions)
- **Reason through it in natural language** ("this seems like X because...")
- Produce a decision based on that reasoning, not just a fixed lookup

**"Multi-agent"** simply means more than one such reasoning step happens, potentially with different *roles*. In your case:
- **Analyst** = "given this evidence, what do I think the answer is?"
- **Critic** = "given the Analyst's opinion, is that reasoning actually convincing?"

This is conceptually similar to how a research paper gets reviewed — one person writes it, another reviews it critically before it's accepted. Two different *roles*, even if (in your case) they're the same underlying "brain" (Qwen) just given different instructions.

---

## 5. Why a local, free LLM instead of paid APIs (GPT-4o etc.)?

Paid APIs (GPT-4o, Claude, etc.) are usually stronger reasoners, but:
- They cost money per request
- They require sending your data to an external server
- Most published "agentic AI" dermatology papers already use paid APIs — so doing the same thing wouldn't be a fresh contribution

Using **Qwen2.5-1.5B-Instruct**, downloaded and run entirely on your own Kaggle GPU:
- Costs $0
- Never sends data anywhere
- Is small enough to run fast, even though it's less "smart" than GPT-4o

**The tradeoff, and why it matters for your defense:** a small model like this doesn't reason as reliably as a huge paid model. You actually *proved* this tradeoff exists in your results (see Section 8 below) — that's not a weakness to hide, it's a finding to report honestly.

---

## 6. Why did the visual evidence features (redness, lesion area) get dropped?

The idea was: extract numbers from the image itself (using classical image-processing code, not AI) — like "how red is this area" or "what % of the image looks like a lesion" — and give those numbers to the LLM as extra clues.

**The problem:** when you checked, these numbers didn't actually *track* severity in the way they should. For example, `lesion_area_pct` was **73% for Mild cases but only 67% for Severe cases** — backwards from what you'd expect (more severe should mean more visible lesion area, not less).

**Why this matters theoretically:** this is a **feature quality problem**, not an AI problem. Feeding a reasoning system (human or AI) bad, non-informative numbers doesn't help it reason better — it can actively confuse it, because the system has no way to know the numbers are unreliable. This is the classic "garbage in, garbage out" principle in machine learning. Simple heuristics like HSV color thresholds are not medically validated — real severity depends on shape, distribution, texture, and context, not just raw pixel color. That's why you correctly dropped this and reasoned only from the CNN's own probabilities instead — a signal you'd already validated (that's literally what the CNN was trained on).

---

## 7. Why is the LLM's own confidence number unreliable? (Calibration)

When Qwen says `"confidence": 0.42`, you might assume that means "I'm 42% sure." But that's not necessarily true for LLMs.

**Calibration** is the technical term for whether a model's confidence numbers actually match its real accuracy. A *well-calibrated* model that says "70% confident" should be right about 70% of the time across many such predictions. Small LLMs are known in research to be **poorly calibrated** — the numbers they output often don't mean what they appear to mean; they're more like a plausible-sounding number than a true probability grounded in the model's internal certainty.

**You proved this empirically**, not just theoretically: across ~90 disagreement cases, Qwen's confidence *never once* exceeded ~0.47 — even in cases where its answer turned out to be correct. If confidence were meaningful, you'd expect at least some high-confidence correct answers. You didn't see that pattern. This is exactly why gating on that number produced a **no-op** (Single-Agent = Baseline exactly) — the number simply wasn't a usable signal.

---

## 8. Why does a second, independent Critic pass work better than a confidence number?

This connects to a general idea in both AI and human decision-making: **a numeric self-rating and an independent second opinion are fundamentally different kinds of check.**

- A confidence number is the *same reasoning process* just outputting an extra digit — if the reasoning itself is flawed, the confidence number inherits that flaw and doesn't catch it.
- An **independent second pass** (the Critic), given a different prompt/role ("scrutinize this, don't just agree"), is forced to actively re-derive an opinion rather than just report a number. It's a different *check*, even from the same underlying model.

This is loosely related to the idea of **ensemble methods** in machine learning — combining multiple opinions (even from similar models) often catches errors that a single pass misses, because errors from independent evaluations don't always line up. Your Critic isn't a fully independent model, but the deliberate change in prompt/role/task is enough to produce a genuinely different judgment — which is exactly why it caught real CNN errors that the plain confidence-gate approach couldn't.

---

## 9. Why did the JSON bug happen? (This is important to understand, not just fix)

LLMs like Qwen don't actually "fill in a form." They generate text **one word (token) at a time**, predicting what's statistically likely to come next based on the prompt. When you ask for JSON like:

```json
{"decision": "confirm_cnn", "final_class": "Acne_Mild", "reasoning": "..."}
```

...the model is essentially "guessing" each part of that text separately, in sequence. There's no built-in rule forcing `decision` and `final_class` to logically agree with each other — the model can write a self-contradictory sentence, the same way a person rushing through a form might tick "No" but then still write an answer in a field that should've been left blank.

**Why this matters for your defense:** it's not a coding mistake on your part — it's a known limitation of using LLMs for structured output, especially small ones. The correct engineering response (which you did) is: **never fully trust the model's raw output as internally consistent — validate it, and if two fields disagree, decide programmatically which one is authoritative** (you chose `decision`, since it's the simpler, more constrained field — easier for a small model to get right than freeform text).

---

## 10. What is McNemar's test, and why did you need it?

Imagine flipping two slightly different coins 693 times each and getting 565 heads vs 570 heads. Is coin B really better, or did it just get lucky this one time?

**Accuracy alone can't answer that.** A 5-image difference out of 693 could easily happen by chance, especially since your two methods (Baseline and Multi-Agent) actually agree on 672 of the 693 images already — the entire comparison boils down to only the images where they disagree.

**McNemar's test** is specifically designed for exactly this situation: comparing two methods on the *same* test set, where what matters isn't overall accuracy but the pattern of **disagreements** between them. It looks at:
- How many times Method A was right and Method B was wrong (16 times, in your case)
- How many times Method B was right and Method A was wrong (21 times)

If these two numbers are close to each other, the difference could easily be random noise. Your result (16 vs 21) gave a **p-value of 0.51** — statisticians generally consider a result "significant" only if p < 0.05. **0.51 is far above that line**, meaning: *based on this data, we cannot confidently say Multi-Agent is actually better — it might just be luck.*

**Why report this instead of hiding it:** a paper that shows "82.25% > 81.53%, done" looks naive to a reviewer who knows to ask "is that difference real?" Showing you tested it — and being honest that it's inconclusive — makes your paper *more* credible, not less, even though the headline number looks smaller/weaker.

---

## 11. Likely Defense Questions & Straight Answers

**Q: Why didn't you just always use the LLM on every image?**
A: The CNN is already reliable when confident; involving the LLM everywhere risks overturning correct answers unnecessarily, and costs more compute for no benefit — we tested this in principle by seeing what happens with ungated overrides, and it hurt accuracy.

**Q: Why is Single-Agent the same as Baseline — isn't that suspicious?**
A: No — we specifically audited it (checked every case obeyed the confidence rule) and confirmed 0 mismatches. It's identical because the rule ("only trust Qwen if it says >50% confident") never triggered — Qwen's confidence never got that high. It's a real finding about LLM calibration, not a bug.

**Q: Why is your accuracy improvement so small, and is it even real?**
A: We ran McNemar's test and found p=0.51 — not statistically significant. We report this honestly as an inconclusive, small positive signal, not a proven improvement. The value of the study is in *why* it behaves this way (Critic vs. confidence-based gating), not in a large headline number.

**Q: Why use a 1.5B parameter model instead of a bigger one?**
A: Speed and free-GPU feasibility on a tight deadline. It's also honest to acknowledge this is a limitation — a larger local model (3B, 7B) might reason more reliably, and that's a natural next step for future work.

**Q: Isn't this just imitating the existing GPT-4o/Qwen-VL agentic paper?**
A: No — that paper uses paid, vision-capable APIs with RAG-based orchestration and reports strong gains. Ours specifically tests the **zero-cost, text-only, no-RAG** version of the idea, and finds a smaller, statistically inconclusive effect — a genuinely different (and more cautious) result, not a copy.

**Q: What would you do differently with more time?**
A: Test on a larger disagreement sample (or bootstrap the current one) for more statistical power; try a slightly larger local model; possibly explore multi-round Critic-Analyst exchange instead of a single pass.
