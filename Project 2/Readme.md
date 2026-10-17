Proposes unrecognised-risk alerting (URA), an ICU sepsis early-warning model trained only on hours before the clinician's first culture order or antibiotic, with a second head that predicts that suspicion action so alerts favour patients the team is not yet acting on. Developed on MIMIC-IV and externally validated on eICU against onset-trained GRU, temporal CNN, XGBoost, physiology-only and bedside-score baselines at a matched burden of 0.5 alerts per patient-day, with pre-suspicion sensitivity as the primary endpoint.


Readme:
# npj Digital Medicine

Private research workspace for developing one manuscript targeting **npj Digital Medicine** within a 90-day research cycle. The journal name is a temporary repository name; rename after the research idea is finalized. This is an independent research project, not an official journal repository.

## Journal and project record

| Field | Value |
| --- | --- |
| Portfolio project | 019 / 100 |
| Target journal | npj Digital Medicine |
| Publisher (supplied) | Nature Portfolio |
| SJR 2025 (supplied) | 4.21 |
| Project lead | @kishormorol |
| GitHub repo | https://github.com/kishormorol/npj-digital-medicine (manuscript in `paper/`) |
| Overleaf project | https://www.overleaf.com/project/6ac5c2111cde93bdfa8c27d3 |
| Overleaf edit link (team) | https://www.overleaf.com/1779238481kcsjtsrjzwmc |
| Overleaf git bridge | `https://git.overleaf.com/6ac5c2111cde93bdfa8c27d3` (mirrors `paper/`) |
| Status | Setup complete; journal analysis pending |
| Research idea / paper title | TBD after literature and scope analysis |
| Cycle start / target completion | TBD / start + 90 days |
| Target output | One complete, internally reviewed manuscript ready for submission |

Publisher and SJR metadata were supplied by the project lead and have not been independently verified. Confirm the journal identity, current scope, metrics, submission rules, article types, and APC before committing to an idea. The 90-day goal concerns manuscript completion; publication timing depends on editorial review.

## Planned team

Five planned participants: the project lead, three research members, and an APC provider. Names, responsibilities, and author order will be finalized as the project develops.

| Slot | Person | Planned responsibility |
| --- | --- | --- |
| Project lead | @kishormorol | Research direction, coordination, methodology, manuscript integration |
| Research member 1 | TBD | Journal scope and literature analysis; related work |
| Research member 2 | TBD | Methods, implementation, data preparation, experiments |
| Research member 3 | TBD | Evaluation, reproducibility, figures, manuscript drafting |
| APC provider / prospective contributor | TBD | APC funding coordination; research contributions to be agreed |

Record actual contributions throughout the project. Final authorship and order must follow the target journal's requirements; APC funding alone does not establish authorship. Record funding and acknowledgments separately where appropriate.

## Research workflow

### 1. Analyze the journal and its published papers

- [x] Verify official journal website, identifiers (ISSN/eISSN), publisher, and author guidelines.
- [x] Document aims and scope, accepted article types, review or invitation requirements, and submission constraints.
- [ ] Choose API sources, coverage dates, search queries, and inclusion/exclusion criteria.
- [ ] Collect permitted paper metadata: DOI, title, abstract availability, authors, dates, article type, keywords, and source links.
- [ ] Preserve source provenance, retrieval timestamps, pagination, missing-data notes, and deduplication decisions.
- [ ] Analyze themes, methods, datasets, evaluation practices, limitations, and recent directions.
- [ ] Identify research gaps supported by specific papers and check adjacent venues for prior work.

API integration is planned for a later phase. Keep credentials out of version control and respect source access and reuse terms. Do not treat unavailable abstracts or full texts as analyzed evidence.

### 2. Select and finalize an idea

- [ ] Prepare a shortlist of 3–5 ideas grounded in the journal analysis.
- [ ] Compare scope fit, novelty, data access, feasibility, compute needs, evaluation quality, and 90-day effort.
- [ ] Select one research question with a clear contribution and measurable success criteria.
- [ ] Write an idea brief: motivation, supporting literature, hypothesis, methods, baselines, datasets, risks, and expected contribution.
- [ ] Agree on member responsibilities and finalize the working paper title.

### 3. Execute the research

- [ ] Establish data permissions and any applicable ethics requirements.
- [ ] Freeze the protocol, baselines, evaluation splits, metrics, and experiment plan.
- [ ] Implement and document reproducible methods.
- [ ] Run experiments, ablations, robustness checks, and error analysis appropriate to the study.
- [ ] Maintain an experiment log and connect findings to supporting artifacts.

### 4. Write and prepare for submission

- [ ] Draft the manuscript alongside the research.
- [ ] Verify claims, citations, tables, figures, limitations, and reproducibility materials.
- [ ] Complete team review and revise the manuscript.
- [ ] Confirm author contributions, author order, funding, conflicts, APC amount or waiver, and journal formatting.
- [ ] Prepare the final manuscript, supplements, and cover letter; obtain all authors' approval before submission.

## 90-day milestones

| Days | Deliverable |
| --- | --- |
| 1–14 | Verified journal profile, API literature collection, scope and opportunity analysis |
| 15–21 | Ranked idea shortlist and approved research brief |
| 22–35 | Data readiness, research protocol, baselines, and pilot results |
| 36–60 | Main experiments or study execution with documented results |
| 61–75 | Additional validation, analysis, figures, and full manuscript draft |
| 76–90 | Internal review, revisions, reproducibility check, and submission package |

## Planned project organization

Create these directories as work begins:

```text
journal/       Verified scope, author guidelines, and journal profile
literature/    API collection scripts, metadata, provenance, and paper notes
ideas/         Opportunity analysis, shortlist, and selected research brief
data/          Data documentation and access instructions
src/           Research implementation
experiments/   Configurations, experiment logs, and results
manuscript/    Draft, references, figures, and submission materials
team/          Responsibilities, contribution records, and meeting notes
```

## Immediate next steps

1. Assign the three research members and APC provider.
2. Set the project start date and milestone owners.
3. Verify the journal profile and define the API literature collection plan.
4. Analyze the evidence before finalizing the paper idea.

