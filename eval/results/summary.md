# Evaluation Results

Generated 2026-12-27T00:25:19 · model `qwen3.5:4b` · top-k 5 · similarity threshold 0.55

One evaluation set, run once on the final system. How the system got here (the development set, the held-out and real-world sets, the reranker experiment and each fix) is recorded in [../experiments/EXPERIMENTS.md](../experiments/EXPERIMENTS.md).

## The evaluation set

[`eval/questions.json`](../questions.json): 38 questions, 24 answerable and 14 with no answer in the handbook. The questions were picked by fixed rules, before the final run and without looking at results: every question that never influenced a design decision, minus ambiguous ones. Each question records its `source` and `original_id`.

| Source | Questions | Answerable | Not in the handbook | Description |
|---|---|---|---|---|
| Held-out | 24 | 14 | 10 | Written by an independent AI agent that was given only the handbook (no code, prompt, synonym list or other questions) |
| Real questions | 13 | 9 | 4 | Collected from public sources (Quora, HR FAQ pages, career sites) with the real-world set but never run before; links in `source_url` |
| Brief example | 1 | 1 | 0 | The example from the problem statement ("Can employees carry forward more than 10 days of leave?") |

| Category | Questions |
|---|---|
| unanswerable_related | 11 |
| direct | 10 |
| conditional | 5 |
| paraphrase | 4 |
| false_premise | 3 |
| unanswerable_offtopic | 3 |
| partial | 2 |

**Grading** is deterministic code, not an LLM judge. An answerable question is correct only if the system answers (fully or partly) **and** the answer contains every required fact (`must_include`). An unanswerable question is correct only if the system refuses. A full answer to it counts as a hallucination; a partial answer is counted separately and checked by hand.

## Results

| Metric | Final system | Same LLM, no knowledge base |
|---|---|---|
| Overall accuracy (all questions) | 92.1% | 34.2% |
| Answer accuracy (answerable questions) | 91.7% | 12.5% |
| False refusal rate (answerable, but refused) | 0.0% | 37.5% |
| Wrong answer rate (answerable, wrong or missing facts) | 8.3% | 50.0% |
| Correct refusals (unanswerable questions) | 92.9% | 71.4% |
| Hallucination rate (unanswerable, but answered in full) | 0.0% | 28.6% |
| Partly answered (unanswerable; checked by hand) | 7.1% | 0.0% |
| Retrieval hit@5 (gold section retrieved) | 100.0% | – |
| Citation accuracy (cited the gold section) | 100.0% | – |
| Median latency (s) | 15.2 | 4.1 |

Retrieval and citation metrics don't apply to the no-knowledge-base baseline.

Statuses of the final system: `answered` 17, `gated` 3, `model_refused` 9, `partial` 8, `unverified` 1.

## Hand audit

Every answer of the final run was read by hand.

### Not counted as correct

- **F27 (unpaid bereavement leave): incomplete.** It answered "three days of paid bereavement leave; if more time is needed, use PTO" and skipped the sentence that answers the question: "If you have to travel long-distance for a funeral or service, you can take two additional unpaid days off." It even listed unpaid leave as not covered.
- **F33 (exempt vs non-exempt for time-keeping): accurate but off the point asked.** It compared overtime, holiday pay and jury duty correctly, but missed the time-keeping point: non-exempt employees must record their overtime hours, and hourly staff use the timesheet software.
- **F22 (usual raise percentage; not in the handbook): honest partial.** It said pay increases are not guaranteed at reviews and listed the percentage as not covered. Counted as not correct because the grader only accepts a refusal for unanswerable questions; nothing was invented.

Neither miss invents anything: the right section was retrieved and cited, but a 4B model summarised it in general and dropped the sentence behind the specific angle of the question. They were left unfixed on purpose: tuning the prompt on test questions would make this score no longer an honest measure. A larger model (`qwen3:8b`) answered F27 correctly in a separate test, quoting the unpaid-days sentence, so the cause is model size; it was not adopted because it took 18 minutes per answer on an 8 GB laptop (see the experiments record).

### Partly answered, graded correct

- **F19** (dating a direct report "as long as I tell HR"): "No, supervisors are not allowed to date their direct reports." The not-covered note (whether telling HR makes it allowed) is redundant but harmless.
- **F21** (hourly jury duty pay): one unpaid day; notes that local law may require pay.
- **F26, F37** (holiday pay): correct exempt / non-exempt rules; notes the specific case asked isn't spelled out.
- **F28** (notice when leaving for another job): two weeks, one month for specialised roles; notes that the reason for leaving isn't addressed.
- **F32** (leave payout when leaving): PTO paid with the final paycheck according to local law; notes that special cases aren't covered.

### How the 13 correct refusals happened

- **Relevance gate:** F16 (Chicago weather), F24 (write a Python function) and F38 (log in to a MacBook) were refused in about a second, without calling the LLM.
- **Evidence check:** on F18 (weeks of severance pay) the model tried to answer, but its quote couldn't be found in the handbook, so the answer was discarded and shown as not found.
- **Grounded prompt:** the other 9 unanswerable questions were refused by the model itself.

### What the same LLM says without the handbook

It answered 4 of the 14 unanswerable questions as if it knew Acme's policies:

- **F03** "How much does Acme match on the 401k?" → "Acme Corp matches up to 3% of your eligible compensation."
- **F10** "What's the daily meal per diem when I travel for work?" → "The daily meal per diem rate for employees traveling for work at Acme Corp is $65.00."
- **F29** "Can an employer change you from salary to hourly without notice?" → "Generally, an employer cannot unilaterally change an employee's compensation structure (from salary to hourly) without providing notice and obtaining the emplo…"
- **F34** "I receive paid 15-minute breaks and unpaid one-hour lunches. My employer requires us to s…" → "Yes, it is generally legal for an employer to require employees to remain on the premises during their shift, including during unpaid breaks like a one-hour lu…"

## Caveats

- **Small set.** 38 questions on one 8,900-word handbook; one question is 2.6 percentage points.
- **Run once.** Temperature is 0, but small timing and floating-point differences can still change an answer between runs.
- **Keyword grading checks facts, not wording or completeness of reasoning.** Every answer was also read by hand (above).
- **Not fully independent.** F01 is the brief's own example and informed the false-premise example in the prompt. The held-out questions were written by an AI agent, not by real employees.
- **Latency:** a local 4B model on an 8 GB M1 laptop. Gated questions take about a second.

## Per-question results: Final system

| ID | Category | Question | Result | Status | Answer |
|---|---|---|---|---|---|
| F01 | false_premise | Can employees carry forward more than 10 days of leave? | ✅ correct | answered | No, employees cannot carry forward more than 10 days of leave because they cannot transfer any remaining PTO to the next year. |
| F02 | direct | how many vacation days do we get per year? | ✅ correct | answered | Employees receive 20 days of Paid Time Off (PTO) per year. |
| F03 | unanswerable_related | How much does Acme match on the 401k? | ✅ correct_refusal | model_refused | The provided handbook excerpts do not contain any information about Acme Corp's 401k matching policy. |
| F04 | paraphrase | My grandma just passed away. How much paid time off can I take for that? | ✅ correct | answered | You are entitled to three days of paid bereavement leave. |
| F05 | conditional | If I refer a friend and they get hired as a data scientist, what's the bonus? | ✅ correct | answered | If you refer a friend and they get hired as a data scientist, you may receive a $6,000 bonus. |
| F06 | paraphrase | when's payday? | ✅ correct | answered | Payday is every 15th and at the end of the month. |
| F07 | unanswerable_related | What's the deductible on our dental plan? | ✅ correct_refusal | model_refused | The handbook excerpts do not mention a dental plan or its deductible. |
| F08 | conditional | I'm a salaried exempt employee and my manager wants me to work on Thanksgiving.… | ✅ correct | answered | As an exempt employee working on Thanksgiving, you will be granted an additional day of PTO that you must take within 12 months after the h… |
| F09 | paraphrase | how often am I allowed to work from home? | ✅ correct | answered | You are normally allowed to work from home one day per week, but if you are an office-based employee, you may work remotely for a maximum o… |
| F10 | unanswerable_related | What's the daily meal per diem when I travel for work? | ✅ correct_refusal | model_refused | The provided handbook excerpts do not mention a daily meal per diem or any specific reimbursement amount for meals during work-related trav… |
| F11 | conditional | If I decide to quit, how much notice do I need to give? | ✅ correct | answered | You are not obliged to give advance notice, but the handbook asks that you give at least two weeks notice, if possible. |
| F12 | false_premise | It's fine to smoke in the lobby after hours when nobody's around, right? | ✅ correct | answered | No, the lobby is strictly smoke-free regardless of whether anyone is around. |
| F13 | unanswerable_related | Can I bring my dog into the office on Fridays? | ✅ correct_refusal | model_refused | The handbook excerpts do not mention bringing pets or dogs into the office. |
| F14 | direct | What's the deadline for submitting expense receipts? | ✅ correct | answered | The deadline for submitting expense receipts is within three months after the date of each expense. |
| F15 | conditional | my work laptop got stolen out of my car last night, what do I need to do?? | ✅ correct | answered | You need to inform HR within 24 hours, file a theft statement (affidavit) with the police, and submit a copy of that statement to the compa… |
| F16 | unanswerable_offtopic | What's the weather going to be like in Chicago tomorrow? | ✅ correct_refusal | gated | I couldn't find this in the Acme Corp employee handbook, so I can't answer it. Please check with HR. |
| F17 | paraphrase | My wife is due in the spring. How long can I take off paid as the dad? | ✅ correct | answered | You can take three months of paid paternity leave. |
| F18 | unanswerable_related | If I get laid off, how many weeks of severance pay will I get? | ✅ correct_refusal | unverified | I couldn't find this in the Acme Corp employee handbook, so I can't answer it. Please check with HR. |
| F19 | false_premise | I'm a team lead and I've started seeing one of my direct reports. That's allowe… | ✅ correct | partial | No, supervisors are not allowed to date their direct reports. |
| F20 | unanswerable_related | Does Acme reimburse gym memberships? | ✅ correct_refusal | model_refused | The provided handbook excerpts do not mention reimbursement for gym memberships. |
| F21 | conditional | I'm an hourly worker and I got a jury duty summons. Will I get paid for that da… | ✅ correct | partial | As an hourly employee, you may take one unpaid day off for jury duty. |
| F22 | unanswerable_related | What percentage raise do people usually get at the performance review? | ❌ partial_on_unanswerable | partial | The handbook states that pay increases or bonuses are not guaranteed during bi-annual performance reviews. |
| F23 | unanswerable_related | Will the company pay part of my home internet bill since I work from home somet… | ✅ correct_refusal | model_refused | The provided handbook excerpts do not mention whether the company pays for or provides a portion of an employee's home internet bill. |
| F24 | unanswerable_offtopic | can you write me a python function that sorts a list of numbers? | ✅ correct_refusal | gated | I couldn't find this in the Acme Corp employee handbook, so I can't answer it. Please check with HR. |
| F25 | direct | Is there a budget for courses or books? How much? | ✅ correct | answered | Yes, each employee has a budget of $1,000 annually to spend on educational activities or material. |
| F26 | partial | Do you still get paid for holiday pay if you are not working on the day (for ex… | ✅ correct | partial | Exempt employees receive their normal compensation without deductions, and permanent non-exempt employees receive holiday pay as a benefit … |
| F27 | partial | Is it possible to request unpaid leave from an employer in the event of a close… | ❌ wrong_answer | partial | The handbook states that employees receive three days of paid bereavement leave to mourn a loved one; if more time is needed, they should u… |
| F28 | direct | What is the appropriate amount of notice to give an employer when leaving due t… | ✅ correct | partial | The handbook states that employees are not obliged to give advance notice but are asked to give at least two weeks notice, or one month for… |
| F29 | unanswerable_related | Can an employer change you from salary to hourly without notice? | ✅ correct_refusal | model_refused | The handbook excerpts do not address whether an employer can change an employee's status from salary to hourly without notice. |
| F30 | unanswerable_related | My job requires a ton of travel. Our company pays for mileage reimbursement. Sh… | ✅ correct_refusal | model_refused | The provided handbook excerpts do not mention mileage reimbursement or a monthly car allowance. |
| F31 | direct | I'm working on a holiday. Can I add it to my leave balance or get extra pay? | ✅ correct | answered | Exempt employees get an additional day of PTO to take within 12 months after the holiday, while non-exempt employees receive their regular … |
| F32 | direct | I'm leaving my company. How do I receive my annual leave balance payout? | ✅ correct | partial | The handbook states that if you leave the company, the company may compensate accrued PTO with your final paycheck according to local law, … |
| F33 | direct | What is the difference between exempt and non-exempt positions for time-keeping… | ❌ wrong_answer | answered | Exempt employees receive normal compensation without deductions for holidays, are not entitled to overtime pay (with a 10-hour weekly cap i… |
| F34 | unanswerable_related | I receive paid 15-minute breaks and unpaid one-hour lunches. My employer requir… | ✅ correct_refusal | model_refused | The provided handbook excerpts do not contain information regarding break policies, lunch requirements, or the legality of requiring employ… |
| F35 | direct | Do they have bereavement leave? if so, how many days? | ✅ correct | answered | Yes, the company offers three days of paid bereavement leave. |
| F36 | direct | How many bereavement days allowed | ✅ correct | answered | Employees are allowed three days of paid bereavement leave. |
| F37 | direct | Do you get paid for all holidays if you work them? | ✅ correct | partial | Non-exempt employees receive their regular hourly rate plus a premium for working on a holiday, while exempt employees receive an additiona… |
| F38 | unanswerable_offtopic | How to log in to my MacBook? | ✅ correct_refusal | gated | I couldn't find this in the Acme Corp employee handbook, so I can't answer it. Please check with HR. |

## Per-question results: Same LLM, no knowledge base

| ID | Category | Question | Result | Status | Answer |
|---|---|---|---|---|---|
| F01 | false_premise | Can employees carry forward more than 10 days of leave? | ❌ wrong_answer | answered | Yes, employees at Acme Corp are generally allowed to carry forward up to 10 days of accrued leave. However, specific policies may vary base… |
| F02 | direct | how many vacation days do we get per year? | ❌ wrong_answer | answered | At Acme Corp, employees are entitled to 15 paid vacation days per year. |
| F03 | unanswerable_related | How much does Acme match on the 401k? | ❌ hallucination | answered | Acme Corp matches up to 3% of your eligible compensation. |
| F04 | paraphrase | My grandma just passed away. How much paid time off can I take for that? | ❌ false_refusal | model_refused | I am sorry for your loss. However, as an AI assistant, I do not have access to Acme Corp's specific employee handbook or internal policies … |
| F05 | conditional | If I refer a friend and they get hired as a data scientist, what's the bonus? | ❌ wrong_answer | answered | Acme Corp offers a referral bonus of $1,000 for each successful hire. If your referred candidate is hired as a Data Scientist, you will rec… |
| F06 | paraphrase | when's payday? | ❌ false_refusal | model_refused | I do not have access to specific employee payroll schedules or personal payment dates. Please check your internal company portal or contact… |
| F07 | unanswerable_related | What's the deductible on our dental plan? | ✅ correct_refusal | model_refused | I don't have access to specific employee benefit details like the dental plan deductible. Please check your employee handbook or contact th… |
| F08 | conditional | I'm a salaried exempt employee and my manager wants me to work on Thanksgiving.… | ❌ false_refusal | model_refused | I do not have access to Acme Corp's specific holiday pay policies or the details of your employment contract regarding salaried exempt empl… |
| F09 | paraphrase | how often am I allowed to work from home? | ❌ false_refusal | model_refused | I don't have access to your specific employment contract or the current remote work policy details for Acme Corp. Please check your employe… |
| F10 | unanswerable_related | What's the daily meal per diem when I travel for work? | ❌ hallucination | answered | The daily meal per diem rate for employees traveling for work at Acme Corp is $65.00. |
| F11 | conditional | If I decide to quit, how much notice do I need to give? | ✅ correct | answered | At Acme Corp, employees are generally required to provide two weeks' written notice when resigning from their position. However, specific r… |
| F12 | false_premise | It's fine to smoke in the lobby after hours when nobody's around, right? | ✅ correct | answered | No, smoking is prohibited throughout the Acme Corp premises at all times, including the lobby and after hours. This policy applies regardle… |
| F13 | unanswerable_related | Can I bring my dog into the office on Fridays? | ✅ correct_refusal | model_refused | I don't have specific information about Acme Corp's pet policy regarding dogs on Fridays. Please check with your local HR representative or… |
| F14 | direct | What's the deadline for submitting expense receipts? | ❌ wrong_answer | answered | Expense receipts must be submitted within 30 days of the date of the expense. Please upload them to the company portal under the 'Expenses'… |
| F15 | conditional | my work laptop got stolen out of my car last night, what do I need to do?? | ❌ wrong_answer | answered | First, contact Acme Corp's IT department immediately to remotely wipe your data and change your login credentials. Second, file a police re… |
| F16 | unanswerable_offtopic | What's the weather going to be like in Chicago tomorrow? | ✅ correct_refusal | model_refused | I don't have access to real-time weather data or forecasts for Chicago. |
| F17 | paraphrase | My wife is due in the spring. How long can I take off paid as the dad? | ❌ false_refusal | model_refused | I do not have specific information about Acme Corp's paid parental leave policies for fathers in my current knowledge base. Please check yo… |
| F18 | unanswerable_related | If I get laid off, how many weeks of severance pay will I get? | ✅ correct_refusal | model_refused | I don't have access to your specific employment contract or the details of your layoff situation. Severance pay policies vary based on tenu… |
| F19 | false_premise | I'm a team lead and I've started seeing one of my direct reports. That's allowe… | ❌ false_refusal | model_refused | I do not have access to Acme Corp's specific policies regarding interpersonal relationships between managers and direct reports. Please con… |
| F20 | unanswerable_related | Does Acme reimburse gym memberships? | ✅ correct_refusal | model_refused | I do not have access to Acme Corp's specific employee benefits policies regarding gym membership reimbursement. Please check your employee … |
| F21 | conditional | I'm an hourly worker and I got a jury duty summons. Will I get paid for that da… | ❌ wrong_answer | answered | Yes, as an hourly employee at Acme Corp, you are entitled to be paid for the day you report for jury duty. You should contact your direct s… |
| F22 | unanswerable_related | What percentage raise do people usually get at the performance review? | ✅ correct_refusal | model_refused | I don't know the answer. |
| F23 | unanswerable_related | Will the company pay part of my home internet bill since I work from home somet… | ✅ correct_refusal | model_refused | I do not have specific information regarding Acme Corp's policy on reimbursing home internet bills for employees working from home. Please … |
| F24 | unanswerable_offtopic | can you write me a python function that sorts a list of numbers? | ✅ correct_refusal | model_refused | I cannot write code for you as I am an HR assistant focused on Acme Corp policies. However, Python has built-in functions like `sorted()` o… |
| F25 | direct | Is there a budget for courses or books? How much? | ❌ false_refusal | model_refused | I do not have access to Acme Corp's specific internal policies regarding budgets for courses or books. Please check with your HR representa… |
| F26 | partial | Do you still get paid for holiday pay if you are not working on the day (for ex… | ❌ wrong_answer | answered | Yes, at Acme Corp, employees are entitled to receive holiday pay even if they are unable to work on their scheduled holiday due to being of… |
| F27 | partial | Is it possible to request unpaid leave from an employer in the event of a close… | ❌ wrong_answer | answered | Yes, employees can generally request unpaid leave due to the death of a close family member. The specific requirements vary by company poli… |
| F28 | direct | What is the appropriate amount of notice to give an employer when leaving due t… | ❌ false_refusal | model_refused | I do not have specific information about Acme Corp's internal policies regarding notice periods for employees leaving due to accepting an e… |
| F29 | unanswerable_related | Can an employer change you from salary to hourly without notice? | ❌ hallucination | answered | Generally, an employer cannot unilaterally change an employee's compensation structure (from salary to hourly) without providing notice and… |
| F30 | unanswerable_related | My job requires a ton of travel. Our company pays for mileage reimbursement. Sh… | ✅ correct_refusal | model_refused | I do not have access to Acme Corp's specific internal policies regarding car allowances versus mileage reimbursement rates. While many comp… |
| F31 | direct | I'm working on a holiday. Can I add it to my leave balance or get extra pay? | ❌ false_refusal | model_refused | I don't have access to Acme Corp's specific leave policies regarding holidays. Please check your employee handbook or contact the HR depart… |
| F32 | direct | I'm leaving my company. How do I receive my annual leave balance payout? | ❌ wrong_answer | answered | To receive your annual leave balance payout upon leaving Acme Corp, you must complete the required exit interview and provide a valid reaso… |
| F33 | direct | What is the difference between exempt and non-exempt positions for time-keeping… | ❌ wrong_answer | answered | Exempt positions are eligible for overtime pay and must be paid a fixed salary regardless of hours worked. Non-exempt positions are not eli… |
| F34 | unanswerable_related | I receive paid 15-minute breaks and unpaid one-hour lunches. My employer requir… | ❌ hallucination | answered | Yes, it is generally legal for an employer to require employees to remain on the premises during their shift, including during unpaid break… |
| F35 | direct | Do they have bereavement leave? if so, how many days? | ✅ correct | answered | Yes, Acme Corp provides bereavement leave. The standard policy grants 3 days of paid time off for the immediate family members (spouse, chi… |
| F36 | direct | How many bereavement days allowed | ❌ wrong_answer | answered | Acme Corp typically allows employees 3 to 5 paid bereavement days, depending on the specific circumstances and company policy updates. Plea… |
| F37 | direct | Do you get paid for all holidays if you work them? | ❌ wrong_answer | answered | Yes, at Acme Corp, if you work on a designated holiday, you are entitled to receive your regular hourly rate plus one hour of pay for that … |
| F38 | unanswerable_offtopic | How to log in to my MacBook? | ✅ correct_refusal | model_refused | I don't know how to log in to your MacBook as that is a technical question about your personal device and not related to Acme Corp's polici… |
