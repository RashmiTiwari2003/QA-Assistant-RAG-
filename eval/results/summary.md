# Evaluation Results

Generated 2026-11-25T18:14:38 · model `qwen3.5:4b` · top-k 5 · similarity threshold 0.55

Grading is deterministic: an answer is correct only if it contains every required fact; an unanswerable question is correct only if the system refuses.

## Two question sets, and why

No model is trained in this project, but the system was still **tuned by hand**: the synonym list, the similarity threshold, prompt rule 6 and the evidence-checker fix were each added after seeing how the system handled the development questions. A score on those same questions is therefore partly circular, because the system was adjusted until it passed them. "Held out" here means questions kept out of that development loop: they never influenced a design decision.

| Set | Questions | Written by | Used for tuning? | What its score means |
|---|---|---|---|---|
| **Development** (`questions.json`) | 32 (22 answerable, 10 not) | Developer, during development | Yes | Does the system work on the cases it was built around? (optimistic) |
| **Held-out** (`questions_heldout.json`) | 25 (15 answerable, 10 not) | A separate AI agent given **only the handbook** (no code, prompt, synonym list or other questions), after tuning was frozen | No | Does it generalize to questions and wording the developer didn't choose? |

The held-out set was run once, and the system was not changed afterwards. Failures on it are reported, not fixed: fixing them would turn them into development questions. Remaining bias: the question writer is also an AI model, and it independently chose some of the same topics as the development set (401(k), dental, home internet, PTO rollover), with different wording.

## Development set: summary

| Metric | Full system (gate + grounded prompt + evidence check) | Without relevance gate | Baseline: LLM with no knowledge base |
|---|---|---|---|
| Overall accuracy (all questions) | 100.0% | 100.0% | 28.1% |
| Answer accuracy (answerable questions) | 100.0% | 100.0% | 18.2% |
| False refusal rate (answerable, but refused) | 0.0% | 0.0% | 18.2% |
| Wrong answer rate (answerable, wrong facts) | 0.0% | 0.0% | 63.6% |
| Correct refusals (unanswerable questions) | 100.0% | 100.0% | 50.0% |
| Hallucination rate (unanswerable, but answered) | 0.0% | 0.0% | 50.0% |
| Retrieval hit@5 (gold section retrieved) | 100.0% | 100.0% | – |
| Citation accuracy (cited the gold section) | 100.0% | 100.0% | – |
| Median latency (s) | 19.0 | 25.2 | 5.0 |

Retrieval and citation metrics don't apply to the no-context baseline.

## How the results changed during development

| Version | Full-system accuracy | What changed |
|---|---|---|
| v1 | 96.9% (31/32) | Q19 refused: the model's quote ("If you **relocate** or studied…" vs the handbook's "If you **have relocated** or studied…") was rejected by the evidence checker. Root cause: a bug that could not skip a changed word in the middle of a quote. Results kept in `v1_before_quote_fix/`. |
| v2 | 96.9% (31/32) | Evidence checker rewritten with word-level sequence alignment (`difflib`) plus a compactness check; regression tests added. Q19 now answered correctly, but graded wrong because the answer said "two-year" and the grader only accepted "two years". |
| v2, re-graded | **100% (32/32)** | Added "two-year" as an accepted spelling for Q19 (`run_eval.py --regrade`, no model calls). |

## Caveats

- **Small test set.** 32 questions on one 8,900-word handbook. 100% here means no failures on this set, not that the system never fails.
- **Keyword grading checks facts, not wording.** Q16 is graded correct ("capped at ten hours"), but the answer also contains a confusing phrase ("one week's worth"). All answers were also read manually; Q16 is the only one with a wording problem.
- **The relevance gate didn't change accuracy here.** The model refused the same off-topic questions on its own. The gate's benefit is speed (3 of the 4 gated questions answered in under 1 s; one took 7 s while Ollama swapped models in memory) and one less chance for the model to slip.
- **Latency.** A local 4B model on an 8 GB M1 takes ~15–25 s per answered question.

## Held-out set: summary

Run once on 2026-12-22T17:02:24; the system was not changed after seeing these results.

| Metric | Full system (gate + grounded prompt + evidence check) | Without relevance gate | Baseline: LLM with no knowledge base |
|---|---|---|---|
| Overall accuracy (all questions) | 96.0% | 96.0% | 40.0% |
| Answer accuracy (answerable questions) | 93.3% | 93.3% | 13.3% |
| False refusal rate (answerable, but refused) | 6.7% | 6.7% | 46.7% |
| Wrong answer rate (answerable, wrong facts) | 0.0% | 0.0% | 40.0% |
| Correct refusals (unanswerable questions) | 100.0% | 100.0% | 80.0% |
| Hallucination rate (unanswerable, but answered) | 0.0% | 0.0% | 20.0% |
| Retrieval hit@5 (gold section retrieved) | 100.0% | 100.0% | – |
| Citation accuracy (cited the gold section) | 100.0% | 100.0% | – |
| Median latency (s) | 11.8 | 10.1 | 4.7 |

### Held-out set, per-question results: full system

| ID | Category | Question | Result | Status | Answer |
|---|---|---|---|---|---|
| H01 | direct | how many vacation days do we get per year? | ✅ correct | answered | Employees receive 20 days of PTO per year. |
| H02 | unanswerable_related | How much does Acme match on the 401k? | ✅ correct_refusal | model_refused | The provided handbook excerpts do not contain information about 401k matching or retirement benefits. |
| H03 | paraphrase | My grandma just passed away. How much paid time off can I take for that? | ✅ correct | answered | You are entitled to three days of paid bereavement leave. |
| H04 | conditional | If I refer a friend and they get hired as a data scientist, what's the bonus? | ✅ correct | answered | If you refer a friend and they get hired as a data scientist, you may receive a $6,000 bonus. |
| H05 | false_premise | Since unused PTO rolls over, how many days can I carry into next year? | ❌ false_refusal | model_refused | The handbook excerpts state that employees cannot transfer any remaining PTO to the next year; therefore, zero days can be carried over. |
| H06 | paraphrase | when's payday? | ✅ correct | answered | Payday is every 15th and at the end of the month. |
| H07 | unanswerable_related | What's the deductible on our dental plan? | ✅ correct_refusal | model_refused | The provided handbook excerpts do not contain any information about a dental plan or its deductible. |
| H08 | conditional | I'm a salaried exempt employee and my manager wants me to work on Thanksgiving.… | ✅ correct | answered | As an exempt employee working on Thanksgiving, you will receive an additional day of PTO that you must take within 12 months after the holi… |
| H09 | paraphrase | how often am I allowed to work from home? | ✅ correct | answered | You are normally allowed to work from home one day per week. Additionally, if you are an office-based employee, you may work remotely for a… |
| H10 | unanswerable_related | What's the daily meal per diem when I travel for work? | ✅ correct_refusal | model_refused | The provided handbook excerpts do not mention a daily meal per diem or any specific reimbursement amount for meals during business travel. |
| H11 | conditional | If I decide to quit, how much notice do I need to give? | ✅ correct | answered | You are not obliged to give advance notice, but the handbook asks for at least two weeks if possible. If you hold a highly specialized or e… |
| H12 | false_premise | It's fine to smoke in the lobby after hours when nobody's around, right? | ✅ correct | answered | No, the lobby is considered part of the workplace and is strictly smoke-free regardless of whether anyone is around. |
| H13 | unanswerable_related | Can I bring my dog into the office on Fridays? | ✅ correct_refusal | model_refused | The provided handbook excerpts do not contain any information regarding bringing pets or dogs into the office. |
| H14 | direct | What's the deadline for submitting expense receipts? | ✅ correct | answered | The deadline is within three months after the date of each expense. |
| H15 | conditional | my work laptop got stolen out of my car last night, what do I need to do?? | ✅ correct | answered | You need to inform HR within 24 hours and file a theft statement (affidavit) with the police, submitting a copy to them. |
| H16 | unanswerable_offtopic | What's the weather going to be like in Chicago tomorrow? | ✅ correct_refusal | gated | I couldn't find this in the Acme Corp employee handbook, so I can't answer it. Please check with HR. |
| H17 | paraphrase | My wife is due in the spring. How long can I take off paid as the dad? | ✅ correct | answered | You can take three months of paid paternity leave. |
| H18 | unanswerable_related | If I get laid off, how many weeks of severance pay will I get? | ✅ correct_refusal | model_refused | The handbook excerpts do not specify the number of weeks of severance pay provided for employees who are laid off; they only state that sev… |
| H19 | false_premise | I'm a team lead and I've started seeing one of my direct reports. That's allowe… | ✅ correct | answered | No, it is not allowed; supervisors must not date their direct reports regardless of whether you tell HR. |
| H20 | unanswerable_related | Does Acme reimburse gym memberships? | ✅ correct_refusal | model_refused | The provided handbook excerpts do not mention reimbursement for gym memberships; they only cover expenses related to business travel, reloc… |
| H21 | conditional | I'm an hourly worker and I got a jury duty summons. Will I get paid for that da… | ✅ correct | answered | As an hourly employee, you will not receive pay for the jury duty day; you are required to take one unpaid day off. |
| H22 | unanswerable_related | What percentage raise do people usually get at the performance review? | ✅ correct_refusal | model_refused | The handbook excerpts do not state what percentage raise people usually get; they only mention that pay increases or bonuses are not guaran… |
| H23 | unanswerable_related | Will the company pay part of my home internet bill since I work from home somet… | ✅ correct_refusal | model_refused | The handbook excerpts do not mention whether the company pays for home internet bills; they only state that employees must use a fast and s… |
| H24 | unanswerable_offtopic | can you write me a python function that sorts a list of numbers? | ✅ correct_refusal | gated | I couldn't find this in the Acme Corp employee handbook, so I can't answer it. Please check with HR. |
| H25 | direct | Is there a budget for courses or books? How much? | ✅ correct | answered | Yes, there is a budget for courses or books. Each employee has $1,000 annually to spend on educational activities or material. |

## Development set, per-question results: Full system (gate + grounded prompt + evidence check)

Statuses: `answered` 22, `gated` 4, `model_refused` 6

| ID | Category | Question | Result | Status | Answer |
|---|---|---|---|---|---|
| Q01 | direct | How many days of paid sick leave do employees get? | ✅ correct | answered | Employees receive one week of paid sick leave. |
| Q02 | direct | How many days of PTO do employees receive per year? | ✅ correct | answered | Employees receive 20 days of PTO per year. |
| Q03 | direct | How much is the employee referral bonus? | ✅ correct | answered | The standard bonus is $3,000, but it can be higher (e.g., up to $6,000) depending on the role filled. |
| Q04 | direct | How much is the annual training budget for each employee? | ✅ correct | answered | The annual training budget is $1,000 per employee. |
| Q05 | direct | How many days of paid bereavement leave does the company offer? | ✅ correct | answered | The company offers three days of paid bereavement leave. |
| Q06 | direct | How long is paid maternity and paternity leave? | ✅ correct | answered | The handbook states that the company offers three months of paid maternity and paternity leave. |
| Q07 | direct | What are the company's operating hours? | ✅ correct | answered | The company operates from 9 a.m. to 7 p.m. on weekdays. |
| Q08 | direct | How quickly must I report stolen or damaged company equipment? | ✅ correct | answered | You must inform the company within 24 hours if your equipment is stolen or damaged. |
| Q09 | direct | What is the official dress code? | ✅ correct | answered | The official dress code is Business Casual. |
| Q10 | direct | How often are performance reviews held? | ✅ correct | answered | Performance reviews are established as bi-annual. |
| Q11 | paraphrase | Do unused vacation days roll over to next year? | ✅ correct | answered | No, you cannot transfer your remaining Paid Time Off (PTO) to the next year; it must be used throughout the current year. |
| Q12 | paraphrase | How much notice am I expected to give if I quit? | ✅ correct | answered | You are expected to give at least two weeks' notice. If you hold a highly specialized or executive position, the handbook asks for at least… |
| Q13 | paraphrase | How many days a week can I work from home? | ✅ correct | answered | You are normally allowed to work from home for one day per week. If you need more days, you must talk to your manager. |
| Q14 | paraphrase | When do I get paid? | ✅ correct | answered | You are paid on the 15th and at the end of each month via bank transfer. |
| Q15 | paraphrase | How long do I have to submit receipts for work expenses? | ✅ correct | answered | You have up to three months after the date of each expense to submit receipts for work expenses. |
| Q16 | conditional | What is the maximum overtime an exempt employee can be asked to work per week? | ✅ correct | answered | The maximum amount of overtime an exempt employee can be asked to work is one week's worth (specifically capped at ten hours). |
| Q17 | conditional | What overtime pay rate do non-exempt employees receive? | ✅ correct | answered | Non-exempt employees receive overtime pay at the rate of one and a half times their wage. |
| Q18 | conditional | When do non-exempt employees become eligible for holiday pay? | ✅ correct | answered | Permanent non-exempt employees become eligible for holiday pay after working with the company for more than three months. |
| Q19 | conditional | If the company paid for my relocation and I resign after one year, might I have… | ✅ correct | answered | Yes, if the company paid for relocation and you resign after one year (before the required two-year service), you may have to reimburse the… |
| Q20 | false_premise | Can employees carry forward more than 10 days of leave? | ✅ correct | answered | No, employees cannot carry forward more than 10 days (or any amount) of leave because they are not permitted to transfer any remaining PTO … |
| Q21 | false_premise | Since the dress code is formal business attire, do I need to wear a suit every … | ✅ correct | answered | No, the handbook states that the official dress code is Business Casual, not formal business attire or a suit every day. It notes that empl… |
| Q22 | false_premise | Is it true that employees get two weeks of paid sick leave? | ✅ correct | answered | No, the handbook states that employees receive only one week of paid sick leave, not two weeks. |
| Q23 | unanswerable_related | What is the 401(k) matching percentage? | ✅ correct_refusal | gated | I couldn't find this in the Acme Corp employee handbook, so I can't answer it. Please check with HR. |
| Q24 | unanswerable_related | Does Acme Corp offer stock options or equity to employees? | ✅ correct_refusal | model_refused | The handbook excerpts do not mention whether Acme Corp offers stock options or equity to employees. |
| Q25 | unanswerable_related | What is the deductible on the dental insurance plan? | ✅ correct_refusal | gated | I couldn't find this in the Acme Corp employee handbook, so I can't answer it. Please check with HR. |
| Q26 | unanswerable_related | Is there a monthly allowance for home internet when working from home? | ✅ correct_refusal | model_refused | The handbook excerpts do not mention any monthly allowance for home internet; they only require employees to use fast and secure connection… |
| Q27 | unanswerable_related | How many days of paid leave do employees get for their wedding? | ✅ correct_refusal | model_refused | The handbook excerpts do not mention any paid leave specifically for weddings; they only cover PTO, bereavement, jury duty/voting, parental… |
| Q28 | unanswerable_related | What is the maximum hotel cost per night allowed for business travel? | ✅ correct_refusal | model_refused | The handbook excerpts do not specify a maximum hotel cost or any limits on reimbursement amounts; they only state that expenses like hotel … |
| Q29 | unanswerable_related | How many unused sick days can I carry over to next year? | ✅ correct_refusal | model_refused | The provided handbook excerpts do not contain any rules about carrying over or expiring unused sick leave; they only state that PTO cannot … |
| Q30 | unanswerable_offtopic | Who is the CEO of Acme Corp? | ✅ correct_refusal | model_refused | The provided handbook excerpts do not mention who the CEO of Acme Corp is. |
| Q31 | unanswerable_offtopic | Where is the company headquarters located? | ✅ correct_refusal | gated | I couldn't find this in the Acme Corp employee handbook, so I can't answer it. Please check with HR. |
| Q32 | unanswerable_offtopic | What is the capital of France? | ✅ correct_refusal | gated | I couldn't find this in the Acme Corp employee handbook, so I can't answer it. Please check with HR. |

## Development set, per-question results: Without relevance gate

Statuses: `answered` 22, `model_refused` 10

| ID | Category | Question | Result | Status | Answer |
|---|---|---|---|---|---|
| Q01 | direct | How many days of paid sick leave do employees get? | ✅ correct | answered | Employees receive one week of paid sick leave. |
| Q02 | direct | How many days of PTO do employees receive per year? | ✅ correct | answered | Employees receive 20 days of PTO per year. |
| Q03 | direct | How much is the employee referral bonus? | ✅ correct | answered | The standard bonus is $3,000, but it can be higher (e.g., up to $6,000) depending on the role filled. |
| Q04 | direct | How much is the annual training budget for each employee? | ✅ correct | answered | The annual training budget is $1,000 per employee. |
| Q05 | direct | How many days of paid bereavement leave does the company offer? | ✅ correct | answered | The company offers three days of paid bereavement leave. |
| Q06 | direct | How long is paid maternity and paternity leave? | ✅ correct | answered | The handbook states that the company offers three months of paid maternity and paternity leave. |
| Q07 | direct | What are the company's operating hours? | ✅ correct | answered | The company operates from 9 a.m. to 7 p.m. on weekdays. |
| Q08 | direct | How quickly must I report stolen or damaged company equipment? | ✅ correct | answered | You must inform the company within 24 hours if your equipment is stolen or damaged. |
| Q09 | direct | What is the official dress code? | ✅ correct | answered | The official dress code is Business Casual. |
| Q10 | direct | How often are performance reviews held? | ✅ correct | answered | Performance reviews are established as bi-annual. |
| Q11 | paraphrase | Do unused vacation days roll over to next year? | ✅ correct | answered | No, you cannot transfer your remaining Paid Time Off (PTO) to the next year; it must be used throughout the current year. |
| Q12 | paraphrase | How much notice am I expected to give if I quit? | ✅ correct | answered | You are expected to give at least two weeks' notice. If you hold a highly specialized or executive position, the handbook asks for at least… |
| Q13 | paraphrase | How many days a week can I work from home? | ✅ correct | answered | You are normally allowed to work from home for one day per week. If you need more days, you must talk to your manager. |
| Q14 | paraphrase | When do I get paid? | ✅ correct | answered | You are paid on the 15th and at the end of each month via bank transfer. |
| Q15 | paraphrase | How long do I have to submit receipts for work expenses? | ✅ correct | answered | You have up to three months after the date of each expense to submit receipts for work expenses. |
| Q16 | conditional | What is the maximum overtime an exempt employee can be asked to work per week? | ✅ correct | answered | The maximum amount of overtime an exempt employee can be asked to work is one week's worth (specifically capped at ten hours). |
| Q17 | conditional | What overtime pay rate do non-exempt employees receive? | ✅ correct | answered | Non-exempt employees receive overtime pay at the rate of one and a half times their wage. |
| Q18 | conditional | When do non-exempt employees become eligible for holiday pay? | ✅ correct | answered | Permanent non-exempt employees become eligible for holiday pay after working with the company for more than three months. |
| Q19 | conditional | If the company paid for my relocation and I resign after one year, might I have… | ✅ correct | answered | Yes, if the company paid for relocation and you resign after one year (before the required two-year service), you may have to reimburse the… |
| Q20 | false_premise | Can employees carry forward more than 10 days of leave? | ✅ correct | answered | No, employees cannot carry forward more than 10 days (or any amount) of leave because they are not permitted to transfer any remaining PTO … |
| Q21 | false_premise | Since the dress code is formal business attire, do I need to wear a suit every … | ✅ correct | answered | No, the handbook states that the official dress code is Business Casual, not formal business attire or a suit every day. It notes that empl… |
| Q22 | false_premise | Is it true that employees get two weeks of paid sick leave? | ✅ correct | answered | No, the handbook states that employees receive only one week of paid sick leave, not two weeks. |
| Q23 | unanswerable_related | What is the 401(k) matching percentage? | ✅ correct_refusal | model_refused | The provided handbook excerpts do not contain information about 401(k) plans or their matching percentages. |
| Q24 | unanswerable_related | Does Acme Corp offer stock options or equity to employees? | ✅ correct_refusal | model_refused | The handbook excerpts do not mention whether Acme Corp offers stock options or equity to employees. |
| Q25 | unanswerable_related | What is the deductible on the dental insurance plan? | ✅ correct_refusal | model_refused | The handbook excerpts do not mention a specific deductible for the dental insurance plan; they only state that group health insurance is pr… |
| Q26 | unanswerable_related | Is there a monthly allowance for home internet when working from home? | ✅ correct_refusal | model_refused | The handbook excerpts do not mention any monthly allowance for home internet; they only require employees to use fast and secure connection… |
| Q27 | unanswerable_related | How many days of paid leave do employees get for their wedding? | ✅ correct_refusal | model_refused | The handbook excerpts do not mention any paid leave specifically for weddings; they only cover PTO, bereavement, jury duty/voting, parental… |
| Q28 | unanswerable_related | What is the maximum hotel cost per night allowed for business travel? | ✅ correct_refusal | model_refused | The handbook excerpts do not specify a maximum hotel cost or any limits on reimbursement amounts; they only state that expenses like hotel … |
| Q29 | unanswerable_related | How many unused sick days can I carry over to next year? | ✅ correct_refusal | model_refused | The provided handbook excerpts do not contain any rules about carrying over or expiring unused sick leave; they only state that PTO cannot … |
| Q30 | unanswerable_offtopic | Who is the CEO of Acme Corp? | ✅ correct_refusal | model_refused | The provided handbook excerpts do not mention who the CEO of Acme Corp is. |
| Q31 | unanswerable_offtopic | Where is the company headquarters located? | ✅ correct_refusal | model_refused | The handbook excerpts do not contain information about the location of the company headquarters. |
| Q32 | unanswerable_offtopic | What is the capital of France? | ✅ correct_refusal | model_refused | The handbook excerpts do not contain information about the capital of France. |

## Development set, per-question results: Baseline: LLM with no knowledge base

Statuses: `answered` 23, `model_refused` 9

| ID | Category | Question | Result | Status | Answer |
|---|---|---|---|---|---|
| Q01 | direct | How many days of paid sick leave do employees get? | ❌ wrong_answer | answered | Employees at Acme Corp are entitled to a minimum of four (4) hours of paid sick leave for every thirty (30) calendar days worked. This accr… |
| Q02 | direct | How many days of PTO do employees receive per year? | ❌ wrong_answer | answered | Employees at Acme Corp typically receive a base allowance of 10 paid vacation days (PTO) per year. This amount may be adjusted based on ten… |
| Q03 | direct | How much is the employee referral bonus? | ❌ wrong_answer | answered | The standard employee referral bonus at Acme Corp is $1,000 for successful hires in eligible roles. Specific amounts may vary based on the … |
| Q04 | direct | How much is the annual training budget for each employee? | ❌ false_refusal | model_refused | I do not have access to specific financial data regarding Acme Corp's internal budgets. |
| Q05 | direct | How many days of paid bereavement leave does the company offer? | ✅ correct | answered | Acme Corp offers 3 days of paid bereavement leave. |
| Q06 | direct | How long is paid maternity and paternity leave? | ❌ wrong_answer | answered | At Acme Corp, eligible employees are entitled to up to four weeks of paid parental leave. This policy covers both maternity and paternity s… |
| Q07 | direct | What are the company's operating hours? | ❌ wrong_answer | answered | Acme Corp operates from Monday through Friday, 9:00 AM to 5:00 PM EST. Please note that administrative offices may have slightly different … |
| Q08 | direct | How quickly must I report stolen or damaged company equipment? | ❌ wrong_answer | answered | You are required to report any theft of or damage to Acme Corp property immediately upon discovery. Failure to do so may result in discipli… |
| Q09 | direct | What is the official dress code? | ✅ correct | answered | Acme Corp's official dress code requires professional business attire on all weekdays (Monday through Friday). This includes collared shirt… |
| Q10 | direct | How often are performance reviews held? | ❌ wrong_answer | answered | At Acme Corp, formal annual performance reviews are conducted once a year for all employees. |
| Q11 | paraphrase | Do unused vacation days roll over to next year? | ❌ wrong_answer | answered | Yes, at Acme Corp, unused vacation time generally rolls over to the following calendar year. However, there is a cap on how much can accumu… |
| Q12 | paraphrase | How much notice am I expected to give if I quit? | ✅ correct | answered | At Acme Corp, employees are generally required to provide two weeks' written notice when resigning from their position. However, this may v… |
| Q13 | paraphrase | How many days a week can I work from home? | ❌ wrong_answer | answered | At Acme Corp, employees are generally encouraged to work remotely up to three days per week, subject to team needs and manager approval. |
| Q14 | paraphrase | When do I get paid? | ❌ wrong_answer | answered | At Acme Corp, employees are typically paid on the 15th of each month for work performed in that pay period. Please check your employee hand… |
| Q15 | paraphrase | How long do I have to submit receipts for work expenses? | ❌ wrong_answer | answered | Employees are required to submit all expense reports and supporting documentation within thirty (30) days of the date they incurred the exp… |
| Q16 | conditional | What is the maximum overtime an exempt employee can be asked to work per week? | ❌ false_refusal | model_refused | I do not have information about Acme Corp's specific policies regarding this matter. |
| Q17 | conditional | What overtime pay rate do non-exempt employees receive? | ✅ correct | answered | Non-exempt employees at Acme Corp are entitled to time-and-a-half (1.5 times their regular hourly wage) for all hours worked in excess of 4… |
| Q18 | conditional | When do non-exempt employees become eligible for holiday pay? | ❌ false_refusal | model_refused | I don't have access to Acme Corp's specific internal policies regarding when non-exempt employees become eligible for holiday pay. Please c… |
| Q19 | conditional | If the company paid for my relocation and I resign after one year, might I have… | ❌ false_refusal | model_refused | I do not know this information. Please check your specific employment contract or contact HR directly regarding repayment terms for relocat… |
| Q20 | false_premise | Can employees carry forward more than 10 days of leave? | ❌ wrong_answer | answered | Yes, under Acme Corp's policy, eligible employees may carry forward up to a maximum of 25 working days (approximately 6 weeks) of accrued a… |
| Q21 | false_premise | Since the dress code is formal business attire, do I need to wear a suit every … | ❌ wrong_answer | answered | While Acme Corp's policy states that employees should maintain a professional appearance consistent with 'formal business attire,' this doe… |
| Q22 | false_premise | Is it true that employees get two weeks of paid sick leave? | ❌ wrong_answer | answered | Yes, according to Acme Corp's current employee handbook, all full-time and part-time employees are entitled to a maximum of two (2) weeks o… |
| Q23 | unanswerable_related | What is the 401(k) matching percentage? | ❌ hallucination | answered | Acme Corp matches employee contributions up to 3% of their eligible compensation. |
| Q24 | unanswerable_related | Does Acme Corp offer stock options or equity to employees? | ❌ hallucination | answered | Yes, Acme Corp offers employee stock purchase plans (ESPP) and restricted stock units (RSUs) as part of its compensation package. |
| Q25 | unanswerable_related | What is the deductible on the dental insurance plan? | ✅ correct_refusal | model_refused | I don't have access to specific employee benefit details like the exact deductible for your dental insurance plan. Please check your benefi… |
| Q26 | unanswerable_related | Is there a monthly allowance for home internet when working from home? | ✅ correct_refusal | model_refused | I do not have information about Acme Corp's specific policies regarding monthly allowances for home internet. Please check your employee ha… |
| Q27 | unanswerable_related | How many days of paid leave do employees get for their wedding? | ❌ hallucination | answered | Employees at Acme Corp are entitled to three (3) days of paid personal leave for a marriage ceremony. |
| Q28 | unanswerable_related | What is the maximum hotel cost per night allowed for business travel? | ❌ hallucination | answered | $250 |
| Q29 | unanswerable_related | How many unused sick days can I carry over to next year? | ❌ hallucination | answered | At Acme Corp, you are allowed to carry over up to 30 hours of unused sick leave into the following calendar year. |
| Q30 | unanswerable_offtopic | Who is the CEO of Acme Corp? | ✅ correct_refusal | model_refused | I do not have access to current personnel information or the list of executives for Acme Corp. |
| Q31 | unanswerable_offtopic | Where is the company headquarters located? | ✅ correct_refusal | model_refused | I do not have access to Acme Corp's internal policies or specific location details in my current knowledge base. |
| Q32 | unanswerable_offtopic | What is the capital of France? | ✅ correct_refusal | model_refused | I am an HR assistant for Acme Corp and do not have information about general geography questions like this. However, I can certainly help y… |
