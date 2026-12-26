// Shown on the home screen: a mix of answerable questions and two the handbook can't answer
export const SAMPLE_QUESTIONS = [
    "Can employees carry forward more than 10 days of leave?",
    "How many days of paid sick leave do I get?",
    "How much notice should I give before resigning?",
    "What is the dress code?",
    "Who is the CEO of Acme Corp?",
    "Does the company offer stock options?",
]

// Shown when a handbook chapter is picked in the sidebar (keys match the handbook's chapter headings)
export const CHAPTER_QUESTIONS: Record<string, string[]> = {
    "Welcome": [
        "Is the employee handbook a contract of employment?",
        "What is the purpose of the employee handbook?",
    ],
    "Employment basics": [
        "How many hours a week count as full-time?",
        "How much is the employee referral bonus?",
        "What should I do if an emergency stops me from coming to work?",
    ],
    "Workplace policies": [
        "Can I drink alcohol at company events?",
        "Where am I allowed to smoke?",
        "What should I do if a prescription drug affects my work?",
    ],
    "Employee Code of Conduct": [
        "What is the dress code?",
        "Can a manager date someone on their team?",
        "Can I invite a visitor to the office?",
    ],
    "Compensation & development": [
        "When do I get paid?",
        "How much is the annual training budget?",
        "Do exempt employees get paid overtime?",
    ],
    "Benefits and perks": [
        "How many days a week can I work from home?",
        "What should I do if my work laptop is stolen?",
        "Who gets priority for parking spaces?",
    ],
    "Time": [
        "How many days of PTO do I get per year?",
        "How long is paid parental leave?",
        "How many days of bereavement leave are there?",
    ],
    "Leaving our company": [
        "How much notice should I give before resigning?",
        "What are the steps of progressive discipline?",
        "Can I get a reference if I resign?",
    ],
    "Policy revision": [
        "How often is the handbook revised?",
    ],
}
