"""The curated clause knowledge base — the "reference library" RAG retrieves from.

Each entry below is a small, plain-English explainer of a common clause type:
what it is, why it can matter to a non-lawyer, and what to watch for. At analysis
time we'll find the entries most relevant to the user's document and feed them to
Claude as grounding, so each flag can cite a real source.

NEW TO PYTHON? This is a `list` (square brackets) of `dict`s (curly braces). Each
dict is one entry with named fields. You can edit, add, or remove entries freely —
just keep the same field names. After changing this file, re-run the seed script
so the database and its embeddings are rebuilt.

Fields:
  key            short unique id (snake_case) — also used as the citation handle
  title          human-readable name
  applies_to     which document types this is most relevant to
  severity_hint  rough severity this clause type tends to warrant (red/amber/green)
  source         the citation label shown in the UI
  content        the actual knowledge text that gets embedded and retrieved
"""

CLAUSE_KNOWLEDGE = [
    {
        "key": "auto_renewal",
        "title": "Automatic renewal (evergreen) clause",
        "applies_to": ["terms_of_service", "insurance_policy", "rental_lease", "other"],
        "severity_hint": "red",
        "source": "Plain-language clause guide: Automatic renewal",
        "content": (
            "An automatic renewal clause makes the agreement renew itself for another "
            "term unless you cancel by a deadline, often well before the term ends. "
            "These are easy to forget, and missing the cancellation window can lock you "
            "into another full term and additional charges. Watch for how much advance "
            "notice you must give, how you must give it (email, certified mail), and "
            "whether prices can rise on renewal. The practical risk is paying for "
            "something you meant to stop."
        ),
    },
    {
        "key": "mandatory_arbitration",
        "title": "Mandatory binding arbitration",
        "applies_to": ["terms_of_service", "loan_agreement", "job_offer", "other"],
        "severity_hint": "red",
        "source": "Plain-language clause guide: Arbitration",
        "content": (
            "A mandatory arbitration clause requires you to resolve disputes through a "
            "private arbitrator instead of going to court. Arbitration can be faster, "
            "but it usually means giving up a public trial, limited rights to appeal, "
            "and sometimes paying fees toward the process. The party that wrote the "
            "contract often picks the arbitration rules and forum. The key thing to "
            "understand is that you may be waiving your normal right to sue in court."
        ),
    },
    {
        "key": "class_action_waiver",
        "title": "Class action waiver",
        "applies_to": ["terms_of_service", "loan_agreement", "other"],
        "severity_hint": "red",
        "source": "Plain-language clause guide: Class action waiver",
        "content": (
            "A class action waiver says you can only bring claims individually, not as "
            "part of a group lawsuit. This matters most for small harms spread across "
            "many people, where suing alone may cost more than it is worth, so a waiver "
            "can make some claims impractical to pursue. It often appears next to an "
            "arbitration clause."
        ),
    },
    {
        "key": "jury_trial_waiver",
        "title": "Waiver of jury trial",
        "applies_to": ["loan_agreement", "rental_lease", "other"],
        "severity_hint": "amber",
        "source": "Plain-language clause guide: Jury trial waiver",
        "content": (
            "A jury trial waiver means that if a dispute does reach court, a judge "
            "decides it rather than a jury. It is common in commercial contracts. The "
            "effect on you depends on the situation, so it is usually worth understanding "
            "but not always a major risk on its own."
        ),
    },
    {
        "key": "liability_limitation",
        "title": "Limitation of liability",
        "applies_to": ["terms_of_service", "insurance_policy", "other"],
        "severity_hint": "amber",
        "source": "Plain-language clause guide: Limitation of liability",
        "content": (
            "A limitation of liability clause caps how much the other party must pay you "
            "if something goes wrong — often limited to the fees you paid, and excluding "
            "indirect or consequential damages. It shifts risk onto you. Look at what the "
            "cap actually is and whether it is reasonable for the kind of harm that could "
            "realistically happen."
        ),
    },
    {
        "key": "liability_waiver",
        "title": "Liability waiver / release",
        "applies_to": ["other", "insurance_policy"],
        "severity_hint": "red",
        "source": "Plain-language clause guide: Liability release",
        "content": (
            "A liability waiver (or release) asks you to give up the right to hold the "
            "other party responsible if you are harmed, sometimes even for their own "
            "negligence. These are common for activities and services. Because you may be "
            "signing away the ability to recover for an injury or loss, it is worth "
            "reading exactly what you are releasing and under what conditions."
        ),
    },
    {
        "key": "indemnification",
        "title": "Indemnification (hold harmless)",
        "applies_to": ["terms_of_service", "other", "job_offer"],
        "severity_hint": "red",
        "source": "Plain-language clause guide: Indemnification",
        "content": (
            "An indemnification clause makes you responsible for the other party's losses, "
            "legal costs, or third-party claims in certain situations. In plain terms, you "
            "may have to pay their bills if a problem arises that the clause covers. The "
            "scope can be broad, so the important questions are what exactly you are on the "
            "hook for, and whether your potential exposure is capped."
        ),
    },
    {
        "key": "unilateral_change",
        "title": "Unilateral right to change terms",
        "applies_to": ["terms_of_service", "insurance_policy", "other"],
        "severity_hint": "amber",
        "source": "Plain-language clause guide: Unilateral changes",
        "content": (
            "This clause lets one party change the terms later, sometimes with little or "
            "no notice, while you remain bound. It means the deal you agree to today may "
            "not be the deal tomorrow. Look for whether you get notice of changes and "
            "whether your only option is to accept them or stop using the service."
        ),
    },
    {
        "key": "early_termination_fee",
        "title": "Early termination fee",
        "applies_to": ["rental_lease", "terms_of_service", "other"],
        "severity_hint": "amber",
        "source": "Plain-language clause guide: Early termination",
        "content": (
            "An early termination fee charges you a penalty for ending the agreement "
            "before the term is up. The amount can be a flat fee or several months of "
            "payments. It matters most if your plans might change. Check how the fee is "
            "calculated and whether there are any exceptions (job relocation, military, "
            "uninhabitable conditions)."
        ),
    },
    {
        "key": "late_fee",
        "title": "Late fees and penalties",
        "applies_to": ["rental_lease", "loan_agreement", "other"],
        "severity_hint": "amber",
        "source": "Plain-language clause guide: Late fees",
        "content": (
            "Late fee clauses add charges when a payment is late. Watch the size of the "
            "fee, how quickly it applies (is there a grace period?), and whether late fees "
            "can stack or trigger other consequences like default. Small recurring fees "
            "can add up, so it is worth knowing the exact numbers and timing."
        ),
    },
    {
        "key": "non_refundable_deposit",
        "title": "Non-refundable deposit",
        "applies_to": ["rental_lease", "other"],
        "severity_hint": "red",
        "source": "Plain-language clause guide: Deposits",
        "content": (
            "A non-refundable deposit means money you pay up front will not be returned, "
            "even if the deal falls through or you change your mind. For larger amounts "
            "this is a real financial risk. Be clear on what the deposit covers, the exact "
            "conditions under which it is kept, and whether any portion is refundable."
        ),
    },
    {
        "key": "landlord_entry",
        "title": "Landlord entry and access rights",
        "applies_to": ["rental_lease"],
        "severity_hint": "amber",
        "source": "Plain-language clause guide: Right of entry",
        "content": (
            "Entry clauses say when and how a landlord can enter the property. Many laws "
            "expect reasonable advance notice except in emergencies. A clause allowing "
            "entry at any time without notice is unusual and worth questioning, since it "
            "affects your privacy and quiet enjoyment of the home."
        ),
    },
    {
        "key": "acceleration_clause",
        "title": "Acceleration on default",
        "applies_to": ["loan_agreement"],
        "severity_hint": "red",
        "source": "Plain-language clause guide: Acceleration",
        "content": (
            "An acceleration clause lets the lender demand the entire remaining balance at "
            "once if you miss payments or otherwise default. Instead of catching up on one "
            "missed payment, you could suddenly owe the full loan. The important details "
            "are what counts as a default and whether you get a chance to cure it before "
            "acceleration kicks in."
        ),
    },
    {
        "key": "prepayment_penalty",
        "title": "Prepayment penalty",
        "applies_to": ["loan_agreement"],
        "severity_hint": "amber",
        "source": "Plain-language clause guide: Prepayment penalty",
        "content": (
            "A prepayment penalty charges you for paying off a loan early. It can make "
            "refinancing or early payoff more expensive than expected. If you might pay "
            "the loan off ahead of schedule, check how the penalty is calculated and how "
            "long it applies."
        ),
    },
    {
        "key": "variable_interest",
        "title": "Variable or adjustable interest rate",
        "applies_to": ["loan_agreement"],
        "severity_hint": "amber",
        "source": "Plain-language clause guide: Variable rates",
        "content": (
            "A variable interest rate can change over time based on an index, so your "
            "payments can rise. The risk depends on how often it adjusts, what it is tied "
            "to, and whether there is a cap on how high it can go. Knowing the worst-case "
            "payment is the useful question."
        ),
    },
    {
        "key": "confession_of_judgment",
        "title": "Confession of judgment",
        "applies_to": ["loan_agreement", "other"],
        "severity_hint": "red",
        "source": "Plain-language clause guide: Confession of judgment",
        "content": (
            "A confession of judgment clause lets the other party obtain a court judgment "
            "against you without a normal lawsuit or your day in court, often by agreeing "
            "in advance that you owe the money. This can lead to wages or accounts being "
            "taken quickly. It removes significant protections, so it is a clause to take "
            "seriously and have reviewed by a professional."
        ),
    },
    {
        "key": "non_compete",
        "title": "Non-compete / restrictive covenant",
        "applies_to": ["job_offer"],
        "severity_hint": "red",
        "source": "Plain-language clause guide: Non-compete",
        "content": (
            "A non-compete restricts where and for whom you can work after leaving a job, "
            "for a period of time and in a geographic area. It can limit your future "
            "options and earning ability. Enforceability varies a lot by location. The key "
            "details are how long it lasts, how wide it reaches, and what activities it "
            "actually prevents."
        ),
    },
    {
        "key": "ip_assignment",
        "title": "Intellectual property assignment",
        "applies_to": ["job_offer"],
        "severity_hint": "amber",
        "source": "Plain-language clause guide: IP assignment",
        "content": (
            "An IP assignment clause gives your employer ownership of things you create. "
            "Some are limited to work done on the job; broader ones can try to claim things "
            "you make on your own time. If you have side projects, the important question "
            "is whether the clause is limited to work related to the company and done with "
            "company resources."
        ),
    },
    {
        "key": "data_sharing",
        "title": "Sharing or selling personal data",
        "applies_to": ["terms_of_service"],
        "severity_hint": "amber",
        "source": "Plain-language clause guide: Data sharing",
        "content": (
            "This kind of clause describes how your personal data may be shared with or "
            "sold to third parties, used for advertising, or kept after you stop using the "
            "service. The practical question is what data is collected, who it goes to, and "
            "whether you can opt out."
        ),
    },
    {
        "key": "governing_law",
        "title": "Governing law and forum selection",
        "applies_to": ["terms_of_service", "loan_agreement", "other"],
        "severity_hint": "green",
        "source": "Plain-language clause guide: Governing law",
        "content": (
            "A governing law and forum clause picks which place's laws apply and where any "
            "dispute must be filed. This is standard in most contracts. It mainly matters "
            "if the chosen location is far from you, which could make a dispute more "
            "inconvenient or costly to pursue."
        ),
    },
    {
        "key": "severability",
        "title": "Severability",
        "applies_to": ["terms_of_service", "rental_lease", "loan_agreement", "other"],
        "severity_hint": "green",
        "source": "Plain-language clause guide: Severability",
        "content": (
            "A severability clause says that if one part of the contract is found invalid, "
            "the rest still applies. This is standard, ordinary boilerplate and is usually "
            "nothing to worry about. It is included here so the tool can recognize a common "
            "benign clause rather than flag it as a concern."
        ),
    },
]
