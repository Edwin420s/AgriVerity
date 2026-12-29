# Product Scope, Scientific Rigor & Domain Rules

AgriVerity is an **end-to-end Evidence-to-Impact Agricultural Loss Intelligence & Results-Based Financing Platform**, addressing the structural gap between fragmented food-loss evidence, intervention execution, rigorous impact evaluation, independent verification, and conditional funding.

## 1. Evidence Provenance & Classification

Every evidence record preserves original source organisation, authors, publication date, study period, dataset name, DOI/URL, study design, sample size, methodology, limitations, **counter-evidence**, reuse licence, and extraction confidence.

Seven strictly separated evidence classes:
1. `direct_measurement` — physical weighing, laboratory testing, or calibrated instrumentation
2. `survey_reported` — farmer, trader, or aggregator self-reported estimates
3. `modelled` — algorithmic crop-loss models (e.g., APHLIS profiles)
4. `literature_derived` — systematic reviews and peer-reviewed syntheses (e.g., Ceres2030, FAO FLW)
5. `expert_assessed` — structured domain-expert judgement
6. `independently_verified` — audited against an explicit assurance standard
7. `synthetic` — illustrative demonstration records (visibly labelled; never cited as empirical evidence)

## 2. Multi-Dimensional Loss Model

AgriVerity never collapses agricultural losses into a single misleading percentage. Every assessment separates:
- **Physical quantity loss**: `(initial_quantity - remaining_quantity) / initial_quantity * 100`
- **Quality deterioration**: grade shifts (`before -> after`) and defect notes
- **Economic value loss**: separate monetary impact and currency
- **Food safety & compliance**: mycotoxin/aflatoxin/contamination flags
- **Time/duration**: hours spent in the value-chain stage
- **Environmental impact & destination of lost material**: animal feed, compost, landfill, processing

## 3. Thirteen Value-Chain Stages

`production`, `harvest`, `field_handling`, `aggregation`, `drying`, `sorting_grading`, `packaging`, `storage`, `loading_unloading`, `transport`, `wholesale`, `processing`, `retail_distribution`.

## 4. Counter-Evidence & Honest Trade-Offs

- **Intervention Recommender**: Returns explicit `insufficient_evidence` when no matching evidence exists. Always surfaces prerequisites, adoption barriers, risks, counter-evidence, and pessimistic/base/optimistic economic ranges.
- **Impact Evaluation**: Distinguishes `before_after_descriptive` (explicitly labelled non-causal) from `matched_comparison`, `difference_in_differences` (automatic DiD calculation), and `randomised_evaluation`. Reports confidence intervals and price/cost sensitivity.
- **Verification**: Requires independent accredited reviewer (blocks self-verification and same-organisation approval), mandatory supporting evidence, hashed rationale, and dispute/appeal resolution.
- **Conditional Finance**: Warehouse receipt tokenisation is gated until enforceable custodian legal title is confirmed; insurance claim decisions remain under insurer/assessor authority.
