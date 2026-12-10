# Related Work reference audit (A*/Q1 rule)

Updated 10 Dec 2026 (ACL 2027 version, about one page). Rule: every cited paper must be an A* conference main-track paper or a Q1 journal paper. Findings papers and preprints are flagged.

## Kept: 29 references

Pangea and IndicVisionBench were cut for length and are no longer cited. One paper was added after a related-work check on 10 Dec 2026 (row 31).

| # | Paper | Venue and track | Status |
|---|---|---|---|
| 1 | CVQA (Romero et al.) | NeurIPS 2024, Datasets and Benchmarks | A* |
| 2 | Pangea (Yue et al.) | ICLR 2025 | A* |
| 3 | Centurio (Geigle et al.) | ACL 2025, long paper | A* |
| 4 | PM4Bench (Gao et al.) | EMNLP 2026 main (2026.emnlp-main.666) | A* |
| 5 | SEA-Vision (Yue et al.) | CVPR 2026 (CVF open access) | A* |
| 6 | IndicVisionBench (Faraz et al.) | ICLR 2026 poster | A* |
| 7 | BanglaWild (Shiper et al.) | arXiv only; no acceptance found | **Exception: preprint.** Only Bengali scene-text VLM benchmark and the paper that motivates the project |
| 8 | Where Vision Becomes Text (Steinberg, Gal) | arXiv only (v3); no acceptance found | **Exception: preprint.** Closest prior method; must be cited and compared |
| 9 | OCR Heads (Baek et al.) | EMNLP 2025 main (2025.emnlp-main.1032) | A* |
| 10 | What Do Visual Tokens Really Encode? (Fan et al.) | CVPR 2026 | A* |
| 11 | Towards Interpreting Visual Information Processing (Neo et al.) | ICLR 2025 | A* |
| 12 | Cross-modal Information Flow (Zhang et al.) | CVPR 2025 | A* |
| 13 | LLaVA (Liu et al.) | NeurIPS 2023 (oral) | A* |
| 14 | Lost in Embeddings (Li et al.) | Findings of EMNLP 2025 | **Findings.** Kept because it is the only connector-loss measurement |
| 15 | Eyes Wide Shut (Tong et al.) | CVPR 2024 | A* |
| 16 | MMStar (Chen et al.) | NeurIPS 2024 | A* |
| 17 | Tokenizer unfairness (Petrov et al.) | NeurIPS 2023 | A* |
| 18 | Do All Languages Cost the Same? (Ahia et al.) | EMNLP 2023 main | A* |
| 19 | Do Llamas Work in English? (Wendler et al.) | ACL 2024 long (outstanding paper) | A* |
| 20 | Multilingual encoders fail (Han et al.) | EMNLP 2026 main (2026.emnlp-main.840) | A* |
| 21 | Parrot Captions (Lin et al.) | ECCV 2024 | A* |
| 22 | PLAST (Fan et al.) | Findings of EMNLP 2025 | **Findings.** Kept because your summary relies on it |
| 23 | BASA (Zhu et al.) | ACL 2026 long (2026.acl-long.1392) | A* |
| 24 | Probes with control tasks (Hewitt, Liang) | EMNLP-IJCNLP 2019 | A* |
| 25 | MDL probing (Voita, Titov) | EMNLP 2020 | A* |
| 26 | Probing classifiers (Belinkov) | Computational Linguistics 48(1), 2022 | Journal; **check SJR quartile** (I believe Q1, not confirmed) |
| 27 | Causal tracing / ROME (Meng et al.) | NeurIPS 2022 | A* |
| 28 | Activation patching practices (Zhang, Nanda) | ICLR 2024 | A* |
| 29 | INLP (Ravfogel et al.) | ACL 2020 main | A* |
| 30 | LEACE (Belrose et al.) | NeurIPS 2023 | A* |

## Added after the related-work check (10 Dec 2026)

| # | Paper | Venue and track | Status |
|---|---|---|---|
| 31 | Changing the Script Is Not Recovering the Answer (Nonesung et al.), arXiv 2611.39588 | arXiv only; no venue stated | **Exception: preprint.** Concurrent work: activation patching on Thai and Hindi OCR-VQA with Qwen3-VL-8B, Gemma-3-12B and InternVL3.5-8B. It patches only the last-position hidden state, has no Bengali, and does not separate encoder, connector and LLM. Reviewers will expect it to be cited |

Also seen, not cited (reasons): Do VLMs Read or Rewrite? (arXiv 2607.21617; English, Chinese and Korean; layer analysis of Qwen3-VL-4B only; preprint), Not Truly Multilingual (arXiv 2606.17188; Punjabi scripts; output-level; preprint), Visible Yet Unreadable (arXiv 2509.06996; Chinese and English; output-level; preprint). None covers Bengali or separates the three stages. The gap claim holds as of 10 Dec 2026. Search again just before 4 Jan.

## Removed from the previous version

| Paper | Why removed |
|---|---|
| Devanagari stress test, Reading or Guessing, Diagnosing Visual Ignorance, From Retrieval to Recognition, Chitrapathak, Selective LoRA, SeeTok, African Language Tax, Bharat Scene Text | Preprints; no acceptance found |
| LensVLM | NeurIPS 2026 workshop poster, not main |
| Indic-TunedLens | VarDial 2026 workshop |
| IndicSTR12 | ICDAR 2023 workshops |
| GlotOCR Bench | ICML 2026 GlobalSouthML affinity-event poster, not main |
| The Latin Substrate | Preprint |
| HindiOCR-VLM, Bengali.AI grapheme paper | ICDAR (not A*); Bengali.AI labels are described from the dataset, not cited |
| MTVQA, BanglaMedVQA | Findings of ACL; not needed once Centurio, PM4Bench and CVQA cover the point |
| BanglaVerse, Cross-lingual audit (R) | Preprints; context only |
| Hidden in Plain Sight | COLM 2025 could not be confirmed and COLM has no CORE rank; replaced by Eyes Wide Shut (CVPR 2024) |
| Qwen3-VL and Gemma 3 reports | Technical reports; cite them in Methods where the models are described |

## Corrections to your summary file

- **PM4Bench** (EMNLP 2026 main) is confirmed. Its 10 languages are English, Chinese, Korean, Thai, Vietnamese, Russian, Hungarian, Serbian, Czech and Arabic, so it has no Bengali. The page I read does not mention the 8 H200 GPU figure or the LoRA-hurts-reasoning claim, so I did not use them. Check them in the paper.
- **SEA-Vision** is a CVPR 2026 paper. The 62.85% to 8.17% figures are averages across models.
- **Centurio**: the 'under 10%' non-Latin reading and 'frozen encoder hurts' claims are confirmed (7-10% for non-Latin scripts, 7.1 falling to 3.5 when the encoder is frozen). The 'InternVL2.5 reads 0% of Hindi' claim was not confirmed. The numbers come from the arXiv v1 table; check them against the ACL version.
- **PLAST** is 'Language-Specific Layer Matters' (Findings of EMNLP 2025). It tunes about 14% of parameters.
- **BASA** is 'Beyond Atomic Characters: Glyph-Aware Sub-character Alignment for Low-Resource Multilingual OCR' (ACL 2026 long). The abstract gives no numbers, so 'halves OCR error versus Gemini' and the 5M images / 8 A100 figures are unconfirmed.
- **GlotOCR Bench** is not an A* main paper. **The Latin Substrate** is a preprint and does not study VLMs.
- Dataset links: IndicVisionBench is listed under two Hugging Face owners (AtharvImmverse here, krutrim-ai-labs earlier). Confirm which is official.
