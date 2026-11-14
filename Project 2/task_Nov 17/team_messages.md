# Messages for teammates (copy and paste)

## To the whole team
Hi all. Following our mentor's request, each of us keeps a Word document with our assigned tasks, progress, findings and references, so we can merge them later. Mine is attached (Nurshed_work_log_cohort_tc.docx) as an example of the structure. For the Nov 17 cohort task I have written the extraction and cohort scripts. They have been tested on synthetic data only and not yet run on the real MIMIC-IV and eICU data, so there are no real counts yet. Below are the things I need from each of you. Please reply with a yes/no or a value so I can freeze the cohort definition.

## To Tamima (model)
Hi Tamima, for the cohort I need three answers from you:
1. Splits: I plan to split MIMIC-IV by patient into train/validation/internal test, with eICU as external test only. What ratios do you want (for example 70/15/15)? The split must be by patient, never by stay.
2. Time horizon: the cohort is defined on an hourly grid from ICU admission, and I currently exclude stays with Sepsis-3 onset or t_c in the first 4 h. Do you need anything else (minimum stay length, a 7-day cap on the input window)?
3. t_c definition affects your training target (censoring at t_c). The default is: first antibiotic or first culture on MIMIC-IV; antibiotic only on eICU, because eICU culture data are sparse. Do you agree? Also: should the antibiotic time be the first antibiotic of any kind, or the start of a 3-day course (which excludes one-off prophylaxis)? The code supports both; I recommend the course start.
What you will get from me: one CSV per database with one row per stay (stay id, patient id, hospital id, age, ICU length of stay, Sepsis-3 onset hour, t_c main, t_c culture-only, t_c antibiotic-only). Does this format work for your pipeline? If you need extra columns, tell me now.
Please do not look at any model results on eICU until the OSF registration is recorded.

## To Rownak (evaluation and statistics)
Hi Rownak, the cohort script will give you these counts from data: stays, patients, hospitals, Sepsis-3 n, septic stays with t_c before onset (n and %), and onset minus t_c (median and IQR), for the main, culture-only and antibiotic-only definitions. Questions:
1. Your primary endpoint is the share of septic stays alerted before t_c. I define "before suspicion" as t_c earlier than onset, and the outcome window as [onset - 48 h, min(t_c, onset)). Septic stays where t_c is at or after onset have no pre-suspicion window. Should they stay in the denominator (counted as not alerted before t_c) or be reported separately? This changes the sample-size numbers.
2. The cohort is fixed by the main t_c definition and the two variants are recomputed on the same cohort. Is that acceptable for your analysis plan?
3. eICU hospitals: I will flag hospitals with no recorded cultures and hospitals with Sepsis-3 prevalence under 15%, but will not exclude them unless the team decides. For the bootstrap, which unit do you want (stay)? You told us hospital-level bootstrap is cut.
For the sample-size justification I can send you the counts as soon as the scripts run on real data. Counting stays and septic stays does not break the rule about not looking at test-set results.

## To Joyssree (writing and coordination)
Hi Joyssree, please update HANDOFF.md and the protocol with the following (all dated 14 Nov 2026 unless the team says otherwise):
1. The item "YAIB eICU suspicion time not checked": status is partly checked. From the ricu documentation, eICU uses an antibiotics-only definition (multiple antibiotic administrations, first antibiotic time = suspicion time). The source code has not been read yet; I will confirm after the code check.
2. Pending team decisions, not yet approved: eICU main t_c is antibiotic-based; antibiotic event = any first antibiotic vs start of a 3-day course; eICU hospital exclusion rule; culture-only on eICU.
3. For novelty.md: a correction. The "53%" figure is an AUROC of 0.53 before blood-culture orders in Kamran et al., not a share of patients. Do et al. is now published as JMIR 2026;28:e72083. A commercial pre-suspicion system (TREWS, Bayesian Health, FDA-cleared May 2026) exists, so please check the Saria-lab papers before the novelty conclusion. Details are in cohort_literature_findings.md.
4. Methods: please use my cohort and t_c text only after the counts come from the real run. I will send the flow table and Table 1.
5. Please collect everyone's Word logs into one folder so we can merge them.

## Where I need your help to avoid leaving earlier tasks unfinished
(see the questions at the end of my message to Claude; copy the answers into HANDOFF.md)
