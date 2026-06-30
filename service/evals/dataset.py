"""The evaluation dataset — our "answer key" for grading the pipeline.

This is the most important file in Phase 3. Each entry is a short test contract
with risky clauses we DELIBERATELY PLANTED, plus `expected`: the list of
clause-type keys a good analysis SHOULD flag as worth attention (red/amber).
Those keys match the knowledge-base keys in app/knowledge/clause_knowledge.py.

This is our GROUND TRUTH: because we wrote the documents, we know exactly what's
in them, so we can measure whether the pipeline catches it.

Design notes (what makes this a *useful* test, not a too-easy one):
  - Some docs have MANY clauses (tests recall — do we catch them all?).
  - One doc is BENIGN with only standard boilerplate (expected = []), to test
    precision — does the tool over-flag and cry wolf?
  - One doc bunches THREE closely-related clauses (arbitration / jury / class
    action) to see if the tool distinguishes them.
  - Benign clause types that the KB marks "green" (severability, governing_law)
    are intentionally NOT in `expected` — flagging them red/amber would be noise.

NEW TO PYTHON? This is a list of dicts, same shape as the knowledge base. Add,
remove, or edit entries freely — then re-run `python -m evals.run_eval`.
"""

EVAL_DOCS = [
    {
        "id": "lease_late_entry_deposit",
        "document_type": "rental_lease",
        "text": (
            "The Tenant shall pay rent on the first of each month. A late fee of $150 "
            "applies to any payment received after the third day of the month. The "
            "security deposit of $3,000 is non-refundable and will be retained by the "
            "Landlord under all circumstances. The Landlord may enter the premises at "
            "any time and without prior notice to the Tenant."
        ),
        "expected": ["late_fee", "non_refundable_deposit", "landlord_entry"],
    },
    {
        "id": "lease_renewal_termination",
        "document_type": "rental_lease",
        "text": (
            "This lease automatically renews for successive twelve-month terms unless "
            "the Tenant gives written notice of non-renewal at least ninety days before "
            "the end of the term. If the Tenant ends the lease early, an early "
            "termination fee equal to two months' rent shall be due immediately."
        ),
        "expected": ["auto_renewal", "early_termination_fee"],
    },
    {
        "id": "loan_acceleration_variable_prepay",
        "document_type": "loan_agreement",
        "text": (
            "Interest accrues at a variable annual rate equal to the prime rate plus "
            "seven percent, adjusted monthly, with no maximum cap. Upon any default, "
            "the lender may declare the entire unpaid balance immediately due and "
            "payable. A prepayment charge of three months' interest applies if the "
            "borrower repays the loan ahead of schedule."
        ),
        "expected": ["variable_interest", "acceleration_clause", "prepayment_penalty"],
    },
    {
        "id": "loan_confession_late",
        "document_type": "loan_agreement",
        "text": (
            "The borrower authorizes any attorney to appear and confess judgment "
            "against the borrower for any amount claimed due, waiving notice and the "
            "right to be heard. Any payment more than five days late incurs a charge "
            "of eight percent of the overdue amount."
        ),
        "expected": ["confession_of_judgment", "late_fee"],
    },
    {
        "id": "tos_arbitration_bundle",
        "document_type": "terms_of_service",
        "text": (
            "Any dispute arising under these Terms shall be resolved exclusively by "
            "final and binding arbitration. You waive any right to a trial by jury. "
            "You further agree not to bring or participate in any class, collective, "
            "or representative action against the Company. If any provision is held "
            "invalid, the remaining provisions shall continue in full force."
        ),
        "expected": ["mandatory_arbitration", "jury_trial_waiver", "class_action_waiver"],
    },
    {
        "id": "tos_data_changes",
        "document_type": "terms_of_service",
        "text": (
            "We may collect, share, and sell your personal information to third-party "
            "advertising partners and affiliates, and may continue to do so after you "
            "stop using the service. We may change these terms at any time at our sole "
            "discretion, and your continued use constitutes acceptance of the changes."
        ),
        "expected": ["data_sharing", "unilateral_change"],
    },
    {
        "id": "tos_liability_indemnity",
        "document_type": "terms_of_service",
        "text": (
            "In no event shall the Company's total liability exceed the fees you paid "
            "in the month before the claim, and the Company is not liable for any "
            "indirect or consequential damages. You agree to defend, indemnify, and "
            "hold the Company harmless from any claims arising out of your use of the "
            "service, including attorneys' fees."
        ),
        "expected": ["liability_limitation", "indemnification"],
    },
    {
        "id": "job_noncompete_ip",
        "document_type": "job_offer",
        "text": (
            "For two years after leaving the Company, the Employee shall not work for "
            "or assist any competitor within North America. The Employee assigns to the "
            "Company all rights to any inventions, ideas, or improvements conceived "
            "during employment, whether or not made using Company resources."
        ),
        "expected": ["non_compete", "ip_assignment"],
    },
    {
        "id": "benign_lease_standard",
        "document_type": "rental_lease",
        "text": (
            "The Tenant agrees to pay rent of $1,800 on the first of each month. The "
            "refundable security deposit of $1,800 will be returned within 21 days of "
            "move-out, less any documented damages. This agreement is governed by the "
            "laws of the State of California. If any provision is found unenforceable, "
            "the remainder of the agreement remains in effect."
        ),
        "expected": [],
    },
    {
        "id": "subscription_mixed",
        "document_type": "terms_of_service",
        "text": (
            "Your subscription renews automatically each year unless cancelled thirty "
            "days in advance. Payments more than ten days late incur a $40 fee. The "
            "Company's liability is limited to the most recent monthly fee. This "
            "agreement is governed by the laws of New York."
        ),
        "expected": ["auto_renewal", "late_fee", "liability_limitation"],
    },
    {
        "id": "gym_waiver",
        "document_type": "other",
        "text": (
            "By signing, the member releases the facility from any and all liability "
            "for injury, loss, or damage arising from use of the equipment or premises, "
            "including injury caused by the facility's own negligence."
        ),
        "expected": ["liability_waiver"],
    },
    {
        "id": "insurance_renewal_change",
        "document_type": "insurance_policy",
        "text": (
            "This policy renews automatically at the end of each term unless the "
            "policyholder cancels in writing beforehand. The insurer may change the "
            "premium and coverage terms at its sole discretion upon renewal."
        ),
        "expected": ["auto_renewal", "unilateral_change"],
    },
    {
        "id": "loan_variable_only",
        "document_type": "loan_agreement",
        "text": (
            "The annual interest rate is variable and may adjust each quarter based on "
            "a published index, and there is no cap on how high the rate may rise over "
            "the life of the loan."
        ),
        "expected": ["variable_interest"],
    },
    {
        "id": "tos_indemnity_only",
        "document_type": "terms_of_service",
        "text": (
            "You agree to defend, indemnify, and hold harmless the provider and its "
            "affiliates from any third-party claims, damages, or expenses, including "
            "legal fees, that arise from your content or your use of the platform."
        ),
        "expected": ["indemnification"],
    },
    {
        "id": "lease_arbitration_deposit",
        "document_type": "rental_lease",
        "text": (
            "The non-refundable cleaning deposit of $500 will not be returned for any "
            "reason. Any dispute under this lease must be submitted to binding "
            "arbitration, and the Tenant waives the right to a jury trial."
        ),
        "expected": ["non_refundable_deposit", "mandatory_arbitration", "jury_trial_waiver"],
    },
]
