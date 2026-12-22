# Knowledge Base

## Source

- **Dataset:** US_Employee_Handbook_dataset on Kaggle
- **Link:** https://www.kaggle.com/datasets/abhilashjash/us-employee-handbook-dataset
- **Author:** Abhilash Jash (Kaggle)
- **License:** Apache 2.0 (as listed on the Kaggle dataset page)
- **File:** `USA_Employee_Handbook-Freely_Available.pdf` (34 pages)
- **Downloaded:** 2026-11-25, through Kaggle's public dataset download endpoint:
  `https://www.kaggle.com/api/v1/datasets/download/abhilashjash/us-employee-handbook-dataset`

## Files

| File | What it is |
|---|---|
| `original/USA_Employee_Handbook-Freely_Available.pdf` | The original PDF, unchanged, exactly as downloaded from Kaggle |
| `original/USA_Employee_Handbook-extracted.txt` | Raw text extracted from the PDF (`pdftotext -layout`), unchanged |
| `acme_employee_handbook.md` | **The knowledge base the Q&A system uses.** A cleaned, concrete version for a fictional company, "Acme Corp" |

## Why the handbook was cleaned

The original is a **fill-in-the-blank handbook template**. It has 114 bracketed placeholders such as `[one week]`, `[annual/ bi-annual/ quarterly]` and `[Provide a brief history of your company here…]`. A Q&A system needs concrete facts, so it was turned into a handbook for a fictional company, **Acme Corp**.

Cleaning rules:
1. **Single suggested value → kept as the policy.** `[one week]` became "one week"; `[30 hours]` became "30 hours".
2. **Choice between options → one option picked** (see the table below).
3. **Instructions to the template writer → removed**, e.g. "[Provide a brief history of your company here…]" and "[Insert summary of your workers compensation insurance packages…]".
4. **Conditional U.S. sections → kept.** Acme Corp is treated as a U.S. company covered by FLSA, FMLA and COBRA, so text like "[Insert this if employees are in the U.S: …]" was kept without the bracketed condition.
5. `[Company name]` → **Acme Corp**.
6. The table of contents and the signature/acknowledgement form were removed, and the layout was converted to markdown headings (`##` / `###`) for chunking.

No new policy facts were invented. Every value comes from the original template.

### Choices made where the template offered options

| Section | Template text | Chosen |
|---|---|---|
| PTO carry-over | `[can/cannot] transfer remaining PTO` | **cannot** |
| PTO before accrual | `you [can] use time off you haven't accrued yet` | can |
| Dress code | `[Business/ Business Casual/ Smart Casual/ Casual]` | Business Casual |
| Performance reviews | `[annual/ bi-annual/ quarterly]` | bi-annual |
| Payroll schedule | `[at the end of month/ every 15th and end of month]` | every 15th and end of month |
| Payment method | `[checks/ bank transfers/ cash]` | bank transfer |
| Expense reimbursement method | `[by check]` | by bank transfer (to stay consistent with payroll) |
| Hourly time tracking | `[in clocking in and out/using our timesheet software]` | timesheet software |
| Training budget submission | `[by email/ expenses software]` | expense software |
| Referral reward | `[$3000] or [a trip … / Amazon coupons]` | $3,000 bonus |
| Referral contact | `[HR/recruiters/Talent Acquisition Manager]` | Talent Acquisition Manager |
| Visitor permission | `[HR Manager/ Security Officer/ Office Manager]` | Office Manager |
| Visitor desk | `[reception/ gate/ front-office]` | reception |
| Parking requests | `[HR department/ facilities manager]` | facilities manager |
| Holiday list | `[Good Friday/Easter Monday]` | Good Friday |
| Holiday hours count to overtime | `We [will/ won't] count…` | will |
| Bereavement days | `[consecutive/non-consecutive]` | consecutive or non-consecutive |
| Medical marijuana at work | `You [must not]` | must not |
| Return-to-work support | `[Remote working/ Flexible hours]`, `[Onsite/ External paid day care]` | remote working and flexible hours; onsite paid day care |
