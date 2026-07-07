# Ultra Tech LLC — NLR Sienna Subcontract: Proposal Package

Two print-ready documents for the NLR (National Laboratory of the Rockies) Sienna
software-development, advisory & training subcontract. Both are anchored to our
reference project, the **Ultra Tech Sienna Reference Platform**, built by Waleed and Kamran.

## Deliverables (PDF)

| File | Purpose | Pages |
|------|---------|-------|
| `01_Capability_and_Past_Performance.pdf` | **Capability & Reference-Project Dossier** — a walkthrough of the reference platform with studio screenshots and a requirements-traceability matrix. | 11 |
| `02_Technical_Proposal_UltraTech.pdf` | **Technical & Management Proposal** — cover letter, compliance matrix, technical approach (build · advise · train), **§4 Relevant Experience**, reference project, staffing, management plan. | 10 |

## ⚠️ Before you submit — required fill-ins

This is a US government subcontract, so several items need your real input. Anything
highlighted in amber in the PDF is a deliberate blank.

1. **§4 Relevant Experience (Doc 02, p.7)** — fill the **government** and **commercial**
   project entries with real details: agency/client, period, your role (prime/sub),
   scope and relevance, outcome, and a reference contact. This section answers RFP §3.2
   and is the most important gap to close. (The strongest evidence is anything Waleed or
   Kamran built *in the Sienna environment* or for a government client.)
2. **Signatory** — replace `[Name], [Title]` on the cover letter (Doc 02, p.2) and sign.
3. **Key personnel** — add surnames and short résumés/credentials for Waleed and Kamran,
   or attach CVs (key personnel are usually scored on government bids).
4. **Company eligibility** — confirm SAM.gov registration / UEI, business-size or other
   certifications, and insurance, if the solicitation requires them.
5. **Cost volume** — confirm whether a separate pricing/rates submission and any
   page-limit or format rules apply (check the full solicitation).

Client name is set to **National Laboratory of the Rockies (NLR)** as you confirmed.

## Notes on scope (so the proposal stays on target)

- The RFP does **not** ask for a website/dashboard. The studio screenshots are a
  supplementary showcase; the relevant work is the Julia/Sienna modeling, optimization,
  CI/CD, documentation, and training. Both documents treat the studio as a bonus.
- The reference platform is a **self-funded capability demonstrator**, not a contracted
  client project. It is strong evidence for the 7 Required Capabilities; §4 Relevant
  Experience (above) is where the real client/government past performance goes.

## Accuracy & writing

Copy was fact-checked against the repo and scoped to what it shows (the canonical figures
come from the deterministic pipeline; the Sienna/Julia engine is the authoritative modeling
code; CI runs the system and expansion tests, with opt-in smoke tests for the simulation and
power-flow solves). Both documents were run through the humanizer guidance: no em/en dashes
in the body, no promotional filler.

## Source & assets

- `01_*.html`, `02_*.html` — document sources (HTML + print CSS).
- `assets/doc.css` — shared A4 print stylesheet.
- `assets/ultratech-logo-*.svg` — Ultra Tech brand marks.
- `assets/shot-*.png` — screenshots from the rebranded results studio.

## Regenerate the PDFs

```bash
CHROME="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
"$CHROME" --headless --disable-gpu --no-pdf-header-footer \
  --virtual-time-budget=20000 --run-all-compositor-stages-before-draw \
  --print-to-pdf="02_Technical_Proposal_UltraTech.pdf" \
  "file://$PWD/02_Technical_Proposal_UltraTech.html"
```
