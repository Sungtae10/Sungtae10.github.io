# Promise Ledger | 경영진 약속 이행 검증 AI Agent

> 공시에 적힌 경영진의 약속을 원장(ledger)에 기록하고, 이후 공시에서 이행 근거를 원문과 함께 찾아 검증하는 투자 리서치 보조 AI Agent 기획입니다.
> A concept for an AI agent that records management commitments from corporate disclosures in a ledger and checks later disclosures for source-linked evidence of execution.

**Status:** Independent concept proposal / 기획 단계 (2026-11). This is not a deployed product, a validated investment model, or an award-winning entry. No code has been released yet.

| | |
|---|---|
| Type | Individual project (개인) |
| Stage | Concept and evaluation design (기획·평가 설계) |
| Data | SEC EDGAR, OpenDART (public disclosures only) |
| Intended users | Investment research and stewardship analysts (사람의 판단을 돕는 도구, 자동 투자 판단 아님) |

## Competition record

| Item | Value |
|---|---|
| Competition | 2026 KIC (Korea Investment Corporation) AI Agent Competition, hosted on DAKER (DACON) |
| Submission | Concept proposal (10-page PDF), 2026-11-11, solo entry |
| Preliminary leaderboard | **25th of 1,231 teams (top ~2%)**, score 89.943, as displayed on 2026-12-03 |
| Final round | Not selected (12 finalist teams announced 2026-12-03) |

The leaderboard ranks by total score while the official finalist selection combined expert review (70%) and peer Elo voting (30%); the two orders are not stated to be identical. This record is therefore reported as a leaderboard position, not as an award or a finalist ranking.

## Problem and purpose

Management commitments (for example capacity, capex, product launch or shareholder-return targets) and the evidence of their execution are spread across several reporting periods and documents. Analysts re-read many filings to answer one question: *did the company do what it said, and where is the proof?*

Promise Ledger proposes a traceable workflow that compares stated commitments with later disclosures. It supports analysts; it does not make autonomous investment decisions.

## Proposed workflow: six agent roles

```mermaid
flowchart LR
    P[1 Plan<br/>company, question,<br/>period, scope] --> C[2 Collect<br/>EDGAR · OpenDART<br/>public filings]
    C --> E[3 Extract<br/>commitment, metric,<br/>target, due date, source]
    E --> L[(Commitment<br/>ledger)]
    L --> R[4 Retrieve<br/>hybrid keyword +<br/>semantic search]
    R --> V[5 Verify<br/>numeric check, timing,<br/>citation fidelity,<br/>contradictions]
    V --> A[6 Audit<br/>evidence trail,<br/>abstain if coverage<br/>is insufficient]
    A --> H{Human<br/>review}
```

| Role | Input | Output | Main risk it controls |
|---|---|---|---|
| 1 Plan | Analyst question | Company, period, scope | Asking an unanswerable question |
| 2 Collect | Scope | Permitted public filings | Using unlicensed or private data |
| 3 Extract | Filings | Ledger records (below) | Vague promises treated as measurable targets |
| 4 Retrieve | Ledger record | Candidate evidence passages | Missing the right passage (see lesson below) |
| 5 Verify | Record + evidence | Status with deterministic numeric checks | LLM arithmetic errors, wrong period |
| 6 Audit | All of the above | Source-linked audit record, or abstention | Over-confident conclusions |

## Commitment ledger: proposed record

| Field | Meaning |
|---|---|
| `commitment_text` | Original sentence, quoted verbatim |
| `source` | Filing, date, page or section |
| `metric` / `target` | What is measured and the stated target |
| `due` | Stated or implied deadline |
| `evidence[]` | Later passages with filing, date and location |
| `status` | `met` · `partly_met` · `not_met` · `insufficient_disclosure` · `not_yet_due` |
| `checks` | Numeric recalculation, timing and citation results |
| `reviewer_note` | Human reviewer's decision and reason |

Illustrative record (hypothetical company, not real data):

```json
{
  "company": "Company A (hypothetical)",
  "commitment_text": "We plan to raise annual capacity to 100k units by the end of 2025.",
  "source": {"filing": "2024 annual report", "section": "Business overview"},
  "metric": "annual production capacity",
  "target": "100,000 units",
  "due": "2025-12-31",
  "evidence": [{"filing": "2025 annual report", "section": "Production facilities", "quote": "..."}],
  "status": "insufficient_disclosure",
  "checks": {"numeric": "not_applicable", "timing": "due_passed", "citation": "verified"},
  "reviewer_note": "Capacity figure not disclosed in 2025 filing; do not infer non-execution."
}
```

## Why this design: lesson from earlier work

In [DART-Foresight AI](https://github.com/Sungtae10/dart-foresight-ai), an earlier RAG app on DART annual reports, generated answers stayed grounded when the right passages were found (0/20 hallucinations), but retrieval was the weak point (Hit@4 14/20). Promise Ledger therefore treats retrieval and verification as separate, separately evaluated steps: hybrid retrieval, deterministic numeric checks outside the LLM, and an explicit `insufficient_disclosure` outcome instead of a forced answer.

## Evaluation plan

Planned metrics; **no results are claimed yet**.

| Stage | Metric | How it will be measured |
|---|---|---|
| Extract | Precision / recall of commitment records | Against a human-coded gold set, frozen before model runs |
| Retrieve | Evidence Hit@k | Share of records whose gold evidence appears in the top k |
| Verify | Numeric check accuracy | Recalculation by code compared with the gold calculation |
| Verify | Citation fidelity | Share of cited passages that actually support the status |
| Audit | Abstention correctness | Correct use of `insufficient_disclosure` versus forced labels |
| Overall | Agreement with human reviewers | Cohen's kappa on `status` |

Principles: start with a small semiconductor sample, freeze the human benchmark first, separate missing disclosure from evidence of non-execution, and never infer intent or wrongdoing.

## Roadmap (planned)

1. Gold set: hand-code commitments and evidence for a small sample of Korean and US semiconductor filings.
2. MVP: extraction and ledger storage with source links; numeric checks in code.
3. Retrieval study: compare keyword, semantic and hybrid retrieval on Hit@k.
4. Reviewer interface: show each status with its evidence trail for human sign-off.
5. Write-up: connect to corporate disclosure research (e.g. how firms describe and follow through on strategic commitments).

## Relationship to earlier work

The separately maintained [AI Promise](https://github.com/Sungtae10/ai-promise) is a collaborative Codyssey project focused on corporate AI promises and career preparation. Promise Ledger is an individual follow-on concept focused on investment research and management execution. The earlier team's code and performance metrics are not claimed as Promise Ledger results.

## Scope and limitations

- Public disclosures only; the competition PDF, personal data, proprietary materials and unverified performance claims are excluded from this public summary.
- Research support and education only, not personalized investment advice or automated trading.
- Absence of evidence in filings is reported as `insufficient_disclosure`, not as a broken promise.
