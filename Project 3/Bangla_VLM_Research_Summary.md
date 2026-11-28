# Seeing but Not Reading? Where Vision-Language Models Lose Bengali Script

**Research summary** · Bangla VLM project · Updated 22 Nov 2026
**Target:** ACL 2027 main conference (A* rank). Deadline **4 Jan 2027, 11:59 pm AoE** (January ARR cycle).

---

## 1. The idea in one paragraph

AI models that look at pictures and answer questions (vision-language models, or VLMs) read English text in images well but read Bengali badly. Everyone has shown *that* they fail. Nobody has shown *where* inside the model the Bengali gets lost. Every VLM has three parts: a **vision encoder** (sees the image), a **connector** (passes what it sees to the language part), and a **language model** (writes the answer). We will measure how much Bengali letter information survives at each part, prove which part causes the errors, and then fine-tune **only that part**. There is no new architecture and no new dataset. The contribution is the diagnosis plus a cheap, well-aimed fix.

---

## 2. The 5 main papers behind our research

| # | Paper (venue) | What they found | What they did not do (our opening) |
|---|---|---|---|
| 1 | **SEA-Vision** (arXiv 2603.15409; listed as CVPR 2026, venue to confirm) | Text-reading accuracy falls from 62.85% in English to 8.17% in Burmese. Thai is read well; Khmer and Burmese, with stacked letters like Bengali conjuncts, fail | Only checks the answers. No Bengali. No fix |
| 2 | **PM4Bench** (EMNLP 2026) | Same content in 10 languages. Reading the text (OCR) is the main cause of the drop. Their reinforcement-learning fix needed 8 H200 GPUs; ordinary LoRA on OCR data hurt reasoning | Says "OCR is the problem" but not which part of the model fails. No Bengali |
| 3 | **Centurio** (ACL 2025) | Non-Latin text reading stays under 10% even after OCR training. Freezing the image encoder hurts. InternVL2.5 reads 0% of Hindi | Never looks inside the model. Their fix is "much more data". No Bengali text-in-image test |
| 4 | **PLAST** (Findings of EMNLP 2025, not the main track) | Finding the right layers first and training only those beats full training and LoRA | Works on typed questions, not text inside images. Only checks language-model layers. No Bengali |
| 5 | **BASA** (ACL 2026) | A new connector that learns letter parts halves OCR error compared with Gemini | *Assumes* the connector is the problem and never measures it. New architecture, 5M images, 8 A100 GPUs. No Bengali |

Newer related work found in our scoop checks (Oct 6 to Nov 11): **GlotOCR Bench** (about 68% of wrong answers switch to a familiar script), **Where Vision Becomes Text** and **Lost in Embeddings** (look inside VLMs, but English only), and **The Latin Substrate** (script choice in text-only models). None traces a non-Latin script through a VLM part by part.

---

## 3. The research gap

> **Nobody has followed Bengali letter information from the image to the answer (encoder → connector → language model) inside a VLM, proved where it is lost, and used that finding to choose what to train.**

- Benchmark papers (1, 2, 3) show that models fail but only look at the answers.
- Inside-the-model papers study English only and never separate the encoder from the connector.
- Fix papers (4, 5) choose what to train without measuring first, or assume the answer.

Bengali is a strong test case: a hard script, many speakers, and a close "twin" script (Hindi) with the same letter structure. Comparing the two tells us whether the problem is the **shape** of the letters or the **amount of training data**.

---

## 4. Research questions

| RQ | Question in plain words | What we expect (written before results) |
|---|---|---|
| **RQ1 Where?** | At which part of the model does Bengali letter information disappear? | The encoder still sees it; it is lost at the connector or inside the language model, and the place depends on the connector design |
| **RQ2 What and why?** | Which letter parts vanish first (vowel signs, hasanta, conjuncts), and is it shape or training data? | Small marks vanish first and come back at higher resolution. Hindi, with the same structure, loses less |
| **RQ3 Lost or overridden?** | When the information reaches the language model, why is the answer still wrong? | The language model guesses over it: rare words fail more, and answers drift toward Hindi or English letters |
| **RQ4 Cause and fix?** | Is the located part truly the cause, and does training only that part fix it best? | Repairing that part brings correct answers back; training it alone gets most of the full fine-tune's gain at lower cost, with nothing else breaking |

The success bars for each RQ are in the full plan (`Bangla_VLM_A-star_Research_Plan.docx`) and still need the supervisor's approval.

---

## 5. Datasets (public only, nothing new built)

| Dataset | What is inside | Bengali amount | Our use | Link |
|---|---|---|---|---|
| **IIIT Synthetic word images** (Bengali, Hindi) | Clean printed word images, 32 px tall, tab-separated labels | about 2M (we use the 0.5M test split) | Clean, controlled set for the inside-the-model tests | [Bengali](https://ilocr.iiit.ac.in/dataset/58/) · [Hindi](https://ilocr.iiit.ac.in/dataset/60/) |
| **IndicSTR12** | Real word crops, 12 Indian languages | 3,520 real words | Real-image test | [project page](https://cvit.iiit.ac.in/research/projects/cvit-projects/indicstr) · [real.zip](https://cvit.iiit.ac.in/images/datasets/IndicSTR12/real.zip) |
| **Bharat Scene Text (BSTD)** | Real street-sign word crops, 11 Indian languages + English, JSON labels | about 6,300 crops (train + test) | Main real test; train split for the fix | [GitHub](https://github.com/Bhashini-IITJ/BharatSceneTextDataset) |
| **IndicVisionBench** (ICLR 2026) | Document OCR and VQA in 10 Indian languages | Bengali part of 876 OCR and 1,007 VQA items | Document test; Bengali VQA check | [Hugging Face](https://huggingface.co/datasets/AtharvImmverse/IndicVisionBench) |
| **OCRBench**, **MMStar** | English OCR (1,000) and general VQA (1,500) | none | Check that nothing else breaks | [OCRBench](https://huggingface.co/datasets/echo840/OCRBench) · [MMStar](https://huggingface.co/datasets/Lin-Chen/MMStar) |
| **BanglaVerse** | Bengali VQA and captions, incl. dialects | 1,152 images | Check that nothing else breaks | [project page](https://labib1610.github.io/BanglaVerse) |
| **Bengali.AI** | 168 base letters, 11 vowel signs, 7 consonant marks | label list only | Defines the letter parts we test | [Kaggle](https://www.kaggle.com/competitions/bengaliai-cv19/data) |
| ICDAR 2019 MLT (backup) | Scene text in 10 scripts incl. Bangla | 2,000 images | Backup real crops | [RRC site](http://rrc.cvc.uab.es/?ch=15) |

**Labels for free:** a short script reads each word's Unicode text and splits it into base letter, vowel sign, hasanta and conjunct. Bengali and Hindi use matching Unicode blocks, so one script works for both. Blurred, low-resolution and blank versions are made on the fly at test time; they are views of existing images, not new data.

---

## 6. Models

| Type | Models | Role |
|---|---|---|
| **Open (we look inside)** | Qwen3-VL-4B, InternVL3.5-4B, Gemma 3 4B | Main study. Picked because their connectors work differently |
| Open, scale check | Qwen3-VL-8B in 4-bit | Repeat the inside tests on a bigger model |
| **Paid (answers only)** | **GPT-6.2 Sol** (`gpt-6.2-sol`) and **Gemini 3.1 Pro** (`gemini-3.1-pro-preview`) | Show that even the best commercial models fail on Bengali (step E0). We cannot look inside these |

**Paid model cost (estimate):** list prices are GPT-6.2 Sol $2 input / $10 output per million tokens, and Gemini 3.1 Pro $2 / $12; the batch mode of both halves these. About 4,500 test images per model (1,500 each in Bengali, Hindi and English), at roughly 1,000 input and 500 output tokens each, comes to about **$15 to $20 per model in batch mode, $30 to $50 in total** with a margin for re-runs. To keep the budget at $0, Gemini 3.5 Flash has a free tier and can stand in for Gemini 3.1 Pro.

---

## 7. Methodology

```mermaid
flowchart TD
    A["1. Public datasets<br/>IIIT synthetic, IndicSTR12, BSTD, IndicVisionBench"] --> B["2. Prepare<br/>labels read from Unicode + blurred, low-res, blank views"]
    B --> C
    subgraph C["3. Inside 3 open VLMs: Qwen3-VL-4B, InternVL3.5-4B, Gemma 3 4B"]
        direction LR
        E[Vision encoder] -- H1 --> F[Connector]
        F -- H2 --> G["Language model<br/>H3: every 4th layer"]
        G -- H4 --> H[Answer]
    end
    C --> D1["RQ1 Where is it lost?<br/>E1, E3"]
    C --> D2["RQ2 Which parts, and why?<br/>E2"]
    C --> D3["RQ3 Lost or overridden?<br/>E4"]
    D1 & D2 & D3 --> P["5. Prove the cause<br/>E5: patching + erasure"]
    P --> Q["6. Train only the failing part<br/>E6"]
    Q --> R["7. Check nothing else breaks<br/>E7"]
    R --> S(["Paper: ACL 2027"])
    Z["E0 baseline: open + paid models<br/>GPT-6.2 Sol, Gemini 3.1 Pro, answers only"] --> S
```

An editable copy of this diagram is in `Bangla_VLM_Methodology.drawio` (open it at app.diagrams.net).

**The steps in plain words:**

| Step | What we do | Why |
|---|---|---|
| **E0** Baseline | Ask every model (open and paid) to read Bengali, Hindi and English words; also give the word as typed text | Shows the problem and separates "can't see it" from "can't handle the language" |
| **E1** Where | Save the model's internal features at H1 to H4 and train small linear "probes" to detect each letter part | The point where detection drops is where Bengali is lost |
| **E2** What | Compare letter parts (base, vowel sign, hasanta, conjunct) and Bengali vs Hindi | Tells us *which* parts vanish and whether shape or data is to blame |
| **E3** Real images | Repeat on real crops and at different image sizes | Makes sure the finding holds outside clean images |
| **E4** Lost or overridden | Compare answers with the real image vs a blank image; common vs rare words; watch for drift into another script | Separates "never saw it" from "saw it but guessed" |
| **E5** Proof | Copy features from a clean image into a blurred one at each part (patching); erase the letter information at each part (erasure) | Proves the located part *causes* the errors, which is what reviewers demand |
| **E6** Fix | Train only the located part, and compare with connector-only, LoRA and encoder training at equal budget | Shows the diagnosis picks the best and cheapest fix |
| **E7** Safety check | Re-test OCRBench, MMStar, BanglaVerse and Hindi before and after | Shows nothing else got worse |

**Fair-test rules:** same number of images per script, matched word length, probes trained on one dataset and tested on another, 3 random seeds, 95% confidence intervals, and predictions written down before the results.

---

## 8. Timeline to the deadline (43 days)

```mermaid
gantt
    title Plan to ACL 2027 (deadline 4 Jan 2027)
    dateFormat YYYY-MM-DD
    axisFormat %b %d
    section Experiments
    Setup + E0 baselines        :s1, 2026-11-23, 6d
    E1 to E3 diagnosis          :s2, 2026-11-29, 11d
    Gate (clear drop point?)    :milestone, 2026-12-09, 0d
    E4 and E5 override + proof  :s3, 2026-12-10, 8d
    E6 and E7 fix + checks      :s4, 2026-12-18, 9d
    section Writing
    Write the paper             :w1, 2026-12-10, 18d
    Outside reader              :w2, 2026-12-28, 3d
    Final polish                :w3, 2026-12-31, 4d
    Submit to ACL               :milestone, 2027-01-04, 0d
```

| Step | Dates | Days | Free GPU time (Kaggle T4) | Done when |
|---|---|---|---|---|
| 1. Setup + E0 | Nov 23 to 28 | 6 | about 8 h (+ paid API runs) | Datasets downloaded, labels made, 3 models run, baseline numbers in |
| 2. E1 to E3 diagnosis | Nov 29 to Dec 9 | 11 | about 12 h (probes run on CPU) | **Gate:** a clear drop point for Bengali in at least 2 of 3 models |
| 3. E4 + E5 | Dec 10 to 17 | 8 | about 15 h | Lost-vs-overridden result and causal proof |
| 4. E6 + E7 | Dec 18 to 26 | 9 | about 25 h | Fine-tune table and safety checks |
| 5. Writing | Dec 10 to Jan 3 | 25 (overlaps) | none | Full draft by Dec 27, outside reader Dec 28 to 30 |
| **Submit** | **Jan 4, 2027** | | **about 60 h in total** | |

About 30 free GPU hours per Kaggle account per week means 2 to 3 team accounts are enough. GPU hours are estimates to re-check after the first runs.

**If the Dec 9 gate fails** (no clear drop point), we report where the loss spreads and lead with E4 and E6. **If we fall behind**, the minimum paper is E0, E1, E4, E5 and E6.

---

## 9. Why this can get into an A* conference

| A* reviewers ask for | We give them |
|---|---|
| A real, open gap | The first part-by-part trace of a non-Latin script inside VLMs |
| A clean method | A Bengali vs Hindi twin comparison, cross-dataset tests and control tasks |
| Proof, not only correlation | Patching and erasure at each part (E5) |
| A useful outcome | The diagnosis predicts which part to fine-tune, and that cheap fix wins (E6) |

**ACL rules to remember:** 8-page long paper, a Limitations section and the Responsible NLP checklist are required, and reviewing is double-blind (no names, GitHub or Kaggle links in the paper).

---

**Full details:** `Bangla_VLM_A-star_Research_Plan.docx` (full plan) · `Bangla_VLM_Methodology.drawio` (diagram) · `Literatures/PAPER_NOTES.md` (paper notes)
