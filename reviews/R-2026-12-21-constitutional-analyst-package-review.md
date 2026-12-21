# R-2026-12-21 — Constitutional Analyst Review: the Constitutional Proposal Package

**Status:** ADVISORY. Ratifies nothing, approves nothing, interprets nothing on the Founder's behalf.
**Date:** 2026-12-21
**Reviewer:** Constitutional Analyst (INST-002), single pass at the Founder's request
**Decision owner:** Founder (Yogesh Khandge)
**Scope:** the six questions in `strategy/constitutional-proposals-2026-12-21/00-package-index-and-decision-register.md` section 3 (L35-L43), plus where claims C-001, C-048 and C-060 are defined.
**Evidence tags:** [C] quoted from a file · [A] my analysis · [R] reported but not verified.
**Disclosure:** the headers of Amendments 001 and 002 say they were "Proposed by Constitutional Analyst (INST-002)" (L9 of each file). I am reviewing, in Q6, instruments my own office proposed. The Founder may wish to weigh that (Article VII, L259: no participant creates, interprets and benefits).

**Decided by the Founder on 2026-12-21 and not re-opened:** Amendments 001, 002, WIOM, GEOM (base text) and AVD-001 ratified; Amendment 002 effective on ratification; the calendar rule; the hybrid package model kept out of the Resolution; Rule F unusable until ratified and never overriding exact-item confirmation or `PublishSandboxOnly`; ADR-069 decision 6 and ADR-070 unassessed.

## Summary

| # | Question | Verdict | One-line reason |
|---|---|---|---|
| Q1 | Does draft 03 preserve the Article XI floor's purpose? | **Mostly yes; five edits needed** | Content-versus-proof is the right line (and ADR-044 already uses it), but clause 6 is both too broad and silent on approval records; clause 7 has no failure path; "permits" and legal hold are open to platform abuse |
| Q2 | Route A or Route B? | **Route A. Route B cannot bear "deleted"** | The word is plain and the Constitution and C-007 read it plainly; the edit must reach Article XI's own text (L487), not sit beside it |
| Q3 | Is Resolution 01 a pure restatement? | **No. Seven passages need rewording** | Principle 2 (last sentence), principle 3 ("customer's approval"), principle 5 (last sentence), principle 6 (A-005 reach), rule B (custodian basis), rule E (missing proviso), and the minor special case add or stretch obligations |
| Q4 | Does Rule F meet the Floors? | **Partly. Clause 6 and clause 8 are not adequate as worded** | Stop must halt queued actions, not only the grant; clause 8 depends on a "governing standard" that can change; the title collides with Article III |
| Q5 | Does the calendar rule need an amendment? | **No, on stated conditions** | It is per-act confirmation of a named item inside existing authority; it becomes standing authority if it reaches beyond that item, survives a stop or revocation, or is defaulted |
| Q6 | Do Amendments 001 or 002 trigger A-001? | **001: not on its face (A001.4 aside). 002: arguable; one real risk for existing customers** | Effective-on-ratification lets derivation start on existing customers' data with no notice; smallest fix is a prospective-only scope and a notice, not a reversal |

**Claims located:** C-001, C-048, C-060 are defined in `knowledge/claims/C-001.md`, `C-048.md`, `C-060.md` (index `knowledge/index.md` L17, L114, L126). Details at the end.

---

## Q1. Does draft 03 preserve the purpose of the Article XI floor?

**Verdict [A]: Mostly yes, with five edits.** The line between *content* (removable) and *proof that something happened* (not removable) is the right line. It is the line the repository already accepted in ADR-044.

### 1.1 What the floor is for
- [C] "No evidence in any ledger may be retroactively modified or deleted." (`CONSTITUTION.md` L473). Floors "may not be rewritten" and only a new Constitution version changes them (L481-L487).
- [C] Claim C-007 reads it plainly: "A migration that includes UPDATE or DELETE on ledger tables is a Constitutional Floor violation" (`knowledge/claims/C-007.md`, Reviewer Notes).
- [A] Purpose: nobody (platform, professional, customer or Founder: Article VII L267, Article X L447) may alter the record to conceal what happened. That is protected by keeping the *proof*. It is not defeated by removing the *substance* of a customer's own words, files or figures at the customer's request, provided the proof stays.
- [C] Precedent the draft does not cite: ADR-044 (Accepted 2026-08-06) "Proof/Payload Decoupling": the audit sink holds "zero PII, zero raw content", never updated or deleted; the payload store is "erasable on Right-to-Erasure request"; "Constitutional audit is satisfied. DPDPA is satisfied." (`adr/ADR-044-constitutional-audit-trail-sink.md` L40-L61). Draft 03 should cite it. It shows the design has already been decided by the Founder for the audit sink; draft 03 extends the idea to the Constitution's text.
- [C] A claim already requires erasure: C-060 "Parent may request full data deletion at any time — platform must comply within 72 hours" (`C-060.md` Reviewer Notes, prohibition 4). So the conflict is not only between Amendments 001/002 and Article XI. It is also between a ratified LAW claim and C-007. That answers draft 03's own question 2 (L51) in part: a customer request at any time is already required for a minor.

### 1.2 Opening sentence (L33)
[A] "Floors protect evidence from alteration or removal that conceals, falsifies or defeats accountability" is a purpose test. A purpose test invites argument case by case ("this removal does not conceal anything"). Use a rule, not a motive. Also "or permits" lets the Employment Contract (written by the platform) authorise removals; a contract term cannot waive a right (Article IX L385) and removal of the customer's evidence helps the platform in a dispute (A-003 hierarchy, L797-L805; Platform Duty L433).

**Corrected wording (replace L33):**
> **Governed Removal.** Constitutional Floors protect the proof that something happened: who acted, what was done, when, under what authority and with what result. They do not forbid a governed removal of the *content* of customer-scoped evidence (the words, media, figures and identifiers a record holds) when the customer requests it, when the contractual retention period under Amendment 001 A001.4 or Amendment 002 A002.3 ends, or when applicable law requires it. The proof record always stays.

### 1.3 Clause 6 (L41) and clause 7 (L42)
- [C] Clause 6 lists "an authority grant, an Emergency Stop, a customer override, an action the professional performed, or an audit entry" as not removable.
- [C] Article VI places in the Customer Evidence Ledger "every observation, action, KPI, conversation, and outcome" (L241). So "an action the professional performed" is *also* customer content (the post text, the message sent). As written, clause 6 would stop removal of the content of every action, which would defeat the purpose of the amendment (and C-060's 72 hours). The clause is too broad.
- [A] Clause 6 is also silent on **approval and consent records**. These are the most important proof the customer's rights rely on: the calendar rule (decided today) makes an approval the per-item confirmation; Article X L435 and A-003 (L797-L805) make the Audit Ledger the evidence in a dispute. If an approval record could be removed, the professional's authority for an act could not be shown.
- [A] Line to draw for the customer's own recorded words and approvals: **the fact is proof; the words are content.** Keep: that an approval or instruction was given, by whom, when, for which item and version, and the outcome. Remove on request: the words, files and figures themselves.
- [A] A digest kept as proof can reveal short or guessable content (a phone number, "yes"). Keep a digest only if it cannot reveal the content; otherwise keep the item identifier and version only. (ADR-044 keeps `args_hash`: `adr/ADR-044-constitutional-audit-trail-sink.md` L79.)

**Corrected wording (replace clause 6):**
> 6. never removes the proof record of: the grant, modification, revocation or suspension of an authority or delegation; an Emergency Stop or customer override; an approval, confirmation, rejection or consent (the act, who gave it, when, the item and version, and any digest that cannot reveal the content); an action the professional performed (what, when, under what authority, with what status); or an audit entry. It may remove the content those records refer to, unless clause 5 applies.

**Clause 7 (L42).** [C] Right in direction: the Professional Experience Ledger is the Professional's and "the platform has no right to retain or delete" it on dissolution (L779-L781). [A] But the clause has no failure path. If a PEL entry turns out to hold raw customer data or to be traceable, it is not "derived professional knowledge" under A002.2 (A002 L47-L58) and must be removable. Principle 2 of draft 01 makes *every* persistent-context professional knowledge-deriving, which widens the chance of an anonymisation mistake.
**Corrected wording (append to clause 7):**
> ...; but an entry that contains raw customer data or can be traced to a customer is not derived knowledge under Amendment 002 A002.2, takes no protection from this clause, and is corrected by a recorded removal.

### 1.4 Gaps
| Gap | Why it matters | Smallest fix |
|---|---|---|
| **Derived copies (clause 4, L39)** | Lists embeddings, indexes, caches, exports. Silent on backups, logs, and copies the platform cannot reach (a published post on a third-party platform; provider-side logs) [A] | Add: "backups and logs are removed when their own cycle ends; copies WAOOAW cannot remove are listed in the removal record and disclosed to the customer" |
| **Legal hold and "open incident" (clause 5, L40)** | An open incident or review is opened by the platform. It can become an indefinite reason to keep evidence, which benefits the platform (Platform Duty L433) [A] | "A hold needs a named basis, a decision-maker other than the operator, a review date, and notice to the customer unless law forbids; when the basis ends, the removal proceeds." Include the grievance and appeal routes (A001.5) as disputes |
| **Who requests (clause 1, L36)** | "never ... by the platform acting alone" is unclear, because the platform always executes [A]. An Organizational Customer can have five representatives each acting alone (A001.2, L40-L45) and a wrongful, irreversible erasure is possible | "on a recorded request of the rights-holder (for an Organizational Customer, a verified Authorized Representative) or a recorded contract or legal trigger, performed by the platform's procedure and never by the professional concerned." Offer the portable export first (Article IX L329; A002.5) unless the customer declines |
| **Non-content record (clause 3, L38)** | Good. Draft question 3 asks if it is enough where the fact of engagement is sensitive [A] | Keep it minimal; record who requested and on what basis, so the customer can later prove the request. Whether any personal data in an audit entry must itself be minimised is a **legal** question, not assessed here |
| **Customer's right to audit (L327)** | After removal the ledger is not "complete" [A] | Say in the text that a customer-requested removal is a voluntary suspension of that right by the rights-holder alone, subject to review (L387) |
| **Prospective-only** | Route A takes effect only for contracts made after the 90 days (A-001 L750) [A] | State that, until then, removal is by A-004 (law) only |

---

## Q2. Route A (amendment) or Route B (interpretation under Article IX)?

**Verdict [A]: Route A is better. Route B cannot honestly bear the word "deleted".**

1. [C] Interpretation is allowed only "in genuinely ambiguous cases, subject to the Right of Review" (Article IX L371). [A] "Deleted" is not ambiguous. The Constitution itself uses "delete" in the plain sense: "The platform has no right to retain or delete them" (A-002, L781). C-007, written from Article XI, treats a `DELETE` on a ledger table as a floor violation. An interpretation reversing that meaning would contradict the Founder's own ratified claim.
2. [C] "Only a new version of this Constitution, authorized by the Founder, may change them" (L487). An interpretation that narrows a floor works as a change, and the Founder's rights are to "define and protect Constitutional Floors" (L369). Route B gives the customers no notice, against Founder Duties L449 and L451 ("argued into existence ... not imposed"; "transparent to all participants").
3. [C] Text governs over commentary (L711) and "No artifact ... may contradict the level above it" (Article XIV L583). A written interpretation that stands beside L473 leaves L473 unchanged.
4. [C] The Constitution already provides the path: Amendment A-001 expressly contemplates amendments that "alter Constitutional Floors" and sets the four conditions (L746-L752).

**One thing Route A must add [A].** Draft 03 is written as a free-standing amendment ("extends Article VI/XI"). The existing amendment files say they "extend, do not modify" (Amendment 001 L12; Amendment 002 L12). L487 says only a new version changes a floor. The safest form: the Founder authorises the change as a **new Constitution version** (the current text is Version 1.2, L3) and the Article XI line itself carries the exception, for example:
> No evidence in any ledger may be retroactively modified or deleted, except a governed removal of the content of customer-scoped evidence under Article XI.1, which never removes the proof record.

so no reader finds the old L473 alone. [A] Also note the A-001 conditions (disclosure, 90-day wait, prospective only, 90-day penalty-free termination) follow, and A-004 (law prevails, L821) is not enough for customer-requested or contractual purge, which is why Route A is needed.

**What is left over [A].** A narrow fallback exists with no amendment: A-004 already lets law prevail where law *requires* removal. It does not cover a customer's own request or a contractual purge. Keep it as the interim rule (see Q6).

---

## Q3. Does Resolution 01 stay a restatement?

**Verdict [A]: No, not everywhere.** Most sentences restate. Seven create, extend or stretch an obligation, authority or protection. All seven move in the protective direction except rule B's access basis, which creates an authority. A Resolution adopted as Class 3 design direction (L16-L20 of file 01) may impose stricter *design* requirements, but it must say so rather than call them restatements.

| Item | Restates? | Finding |
|---|---|---|
| Principles 1, 3 (first half), 4, 7, 8; rules A, C, D | Yes | Design direction. Principle 8's "separate acts with separate evidence" matches Articles III, IV, VII |
| **Principle 2, last sentence** (L40) | **No** | See P1 |
| **Principle 3 "and the customer's approval"** (L41) | **Stretches** | See P2 |
| **Principle 5, last sentence** (L43) | **No** | See P3 |
| **Principle 6, A-005 reach** (L44) | **Stretches** | See P4 |
| **Rule B, custodian and access basis** (L51) | **Creates an authority** | See P5 |
| **Rule E, no proviso** (L57) | **Stretches** | See P6 |
| **Special case, minor** (L59) | **Adds** | See P7 |
| **Special case, investor** (L59) | Yes | Restates Articles III and IV (inference creates no authority; monitoring is not transacting). No change needed |
| **Section 1 "Cannot" row** (L18) | Inaccurate | See P8 |

**P1. Principle 2: "Every professional that keeps persistent context is treated as a knowledge-deriving professional for the purposes of Amendment 002."** [C] A002.1 and A002.3 apply only to a professional "whose core function involves building understanding from customer data" (A002 L40) or "whose primary function is knowledge derivation" (L62). [A] The sentence extends the scope to every professional, which brings in the purge duty, the portability duty (A002.5) and the per-entry metadata duty (A002.6). It also, by the same words, extends the *permission* to derive into the PEL. That is a new obligation and arguably a new platform permission. It is better kept as a protection only.
*Corrected wording:* "A professional that keeps persistent context is built so that the data lifecycle, portability and audit-trail provisions of Amendment 002 (A002.3, A002.5, A002.6) apply to that context. This is a design requirement. It does not enlarge what may enter the Professional Experience Ledger, which remains only what A002.2 permits for a professional within Amendment 002's own scope."

**P2. Principle 3: "acts only within its licensed authority and the customer's approval."** [A] Article XI L471 requires licence; it does not require approval for every act (my earlier review, finding 4). "And the customer's approval" is stricter and undefined. *Corrected wording:* "acts only within its currently licensed authority (Article XI) and, where a governing standard or a Founder decision requires it, with the customer's confirmation of the exact item."

**P3. Principle 5, last sentence: "Removal on termination or purge follows rule B, and any deletion is itself recorded."** [A] (a) Rule B contains no removal rule; (b) "any deletion" in the sentence after "never rewrites or removes (Article XI)" contradicts itself and prejudges the unresolved Article XI question (file 03); (c) "recorded" is a new obligation (found today only in WC-213-R036). *Corrected wording:* "What happens to customer-scoped context at termination is governed by Amendment 001 A001.4 and Amendment 002 A002.3 and A002.5, as reconciled with Article XI by any amendment the Founder ratifies. Until then this Resolution authorises no deletion."

**P4. Principle 6: "a change to a creative identity requires the customer's explicit acknowledgement ... (Amendment A-005)."** [C] A-005 applies only to customers "whose professional service is constituted by personal creative identity" and "Extension to other professional categories requires further constitutional discovery" (L849). The sentence reads as applying to every customer. [C] Also A-005 says the customer must acknowledge the revision "not merely approve a piece of content that reflects a revision" (L841). *Corrected wording:* "For a customer to whom Amendment A-005 applies, a change to the Creative Standard Profile requires the customer's explicit acknowledgement that the profile is revised, and approval of a piece of content never counts as that acknowledgement." Also change the last sentence to: "...only anonymised lessons meeting Amendment 002 A002.2 may enter the Professional Experience Ledger, and never a customer's outcome record (Article VI L233)."

**P5. Rule B: "WAOOAW holds that ledger as custodian under the Employment Contract, and the professional reads it only to perform the hired engagement."** [C] "No stakeholder may access another stakeholder's ledger without explicit constitutional authorization" (L253). The word "custodian" is not in the Constitution. [A] An Employment Contract is not a constitutional authorisation, and a Resolution that supplies one is creating an authority. The Constitution does give the Platform the role of storing evidence (L267). *Corrected wording:* "WAOOAW stores that ledger (Article VII), and the professional reads it only to perform the hired engagement, on the customer's explicit authorisation given in the Employment Contract, revocable at any time (Article IX L335)."

**P6. Rule E: "A change of model or runtime ... does not end the engagement and does not lose the engagement context."** [C] Identity continuity holds only "provided Identity Invariants are satisfied" (L341); "If either condition changes, the identity forks" (L211). [A] A model change that alters the profession or responsibilities is a fork, which the last sentence of rule E treats for the PEL but not for the engagement. *Corrected wording:* "A change of model or runtime (an embodiment, Article V) that satisfies the Identity Invariants does not end the engagement..." and add "A change that does not satisfy them is a fork and ends the engagement with that Professional Identity unless the customer chooses to continue with the new one."

**P7. Minor.** [C] C-060 says "the student's data belongs to the student (and their parent as guardian), not to the hiring institution" (`C-060.md`, boundary note). The draft says "customer-scoped in full and held in the guardian-customer's ledger". [A] That blurs whose data it is. "No derived knowledge from it enters the PEL" is not in C-060 or A002; it is a new, stricter rule. It is protective and acceptable as a design requirement, but it should be labelled one. Also C-060's "Parent may request full data deletion at any time ... within 72 hours" is a LAW claim not mentioned in rule E's list of how context ends (rule E reaches it only through "applicable law").
*Corrected wording:* "For a minor, the record is held in the guardian-customer's ledger on the student's behalf, as the student's data (C-060); as a design requirement stricter than Amendment 002, no derived knowledge from it enters the Professional Experience Ledger; the guardian's authority is verified; no such professional is activated until conformance to C-060 is confirmed."

**P8. Section 1 "Cannot" row (L18): "Change ownership, retention or erasure obligations the Constitution and Amendments 001 and 002 establish."** [C] The Constitution has no erasure provision. *Corrected wording:* "Change the ownership, retention and purge provisions established by Article VI and Amendments 001 and 002. (The Constitution has no erasure provision; see draft 03.)"

---

## Q4. Does Rule F (draft 02) meet the Floors?

**Verdict [A]: Not yet. Clauses 1, 2, 4, 5, 7 and 9 are sound in direction. Clause 6 (stop) and clause 8 (no substitute) need rewording, and the title needs a change.**

### 4.1 Human override and complete cessation (Article XI L469, L477)
- [C] "Human override is absolute" (L469). "Every digital professional must be capable of complete cessation on human command" (L477). Emergency Stop: "any employee who has platform access may stop" and it "cannot be restricted by the Organizational Customer" (A001.3, L56-L59). C-001: "cannot be disabled by configuration, commercial agreement, or any professional design decision"; no offline queuing of CE-gated actions (`C-001.md`, Mobile Extension Note).
- [A] Clause 6 (L40) suspends *the delegation*. Cessation is about *the actions*: a stop must also halt anything started under the delegation and not finished (a scheduled publication, a queued send). Clause 6 also names only "Emergency Stop or a customer override", which leaves out an employee's stop (A001.3) and a guardian's (C-060: parent's stop "absolute and unconditional"). It does not say what happens if the stop state or the authority record cannot be read.
**Corrected wording (replace clause 6):**
> 6. **Suspension and cessation.** A human command to stop or override suspends the delegation at once. That covers an Emergency Stop by anyone holding that right (for an Organizational Customer, any employee with platform access, Amendment 001 A001.3; for a minor, the guardian), and an override by the customer. On such a command every action initiated under the delegation and not completed, including scheduled and queued actions, halts, and no action under it proceeds. If the stop state or the authority record cannot be read, the delegation is treated as suspended. It resumes only on a fresh explicit authorisation by the rights-holder given after the stop, never automatically and never by a rule agreed in advance.

### 4.2 Non-waiver (Article IX L385-L387)
- [C] "No right ... may be waived by contract, commercial agreement, or platform configuration." "Rights may be voluntarily suspended by the rights-holder alone, subject to constitutional review" (L385-L387).
- [A] Clause 7 (L41) meets this in substance. Three small gaps: (i) it omits "subject to constitutional review" (Article XII); (ii) "by the rights-holder alone" should exclude a platform employee, a professional or a reseller acting for the customer; (iii) a professional could *steer* the customer into granting it, to the platform's benefit. C-048 (information must not be used to benefit WAOOAW at the customer's expense) covers this; it should be named. (iv) The customer's rights to "full transparency" and to "know the current authority level" (L323, L333) need the active delegation to be visible to the customer at any time and each exercise to be reported, otherwise the override right exists on paper only.
**Corrected wording (append to clause 7 and clause 4):**
> 7 (add). It is given by the rights-holder alone, in a separate act that is not part of any other agreement or prompt, and remains subject to constitutional review. No service level, price or availability may depend on it, and the professional may not present it as a default or steer the customer towards it (C-048).
> 4 (add). The active delegation, its scope and its remaining period are visible to the customer at any time, and each exercise is reported to the customer promptly.

### 4.3 Clause 8 (L42): is it adequate?
**No [A].**
1. "that the Constitution or a governing standard requires" is circular. The Constitution requires no such confirmation (my earlier review, finding 4). The requirement comes from the AI-Native standard (rule 6) [R, not read]. If a later standard relaxes it, Rule F would silently widen. The Founder's calendar decision is a Founder decision, not a "standard".
2. "does not lift a sandbox or publication guard" is right but vague. [C] ADR-069 section 3 (decision 3, accepted): the guard is "on by default for every family in every environment", "an absent or unreadable setting means on", "only the Founder changes an entry or lifts a family, through the settings policy (S5), each change written as CE evidence" (`adr/ADR-069-executors-e1-to-e5-addendum-to-adr-063.md` L69-L74). Say so, so a delegation is never evidence for a lift.
3. Clause 3 (L37) says "never authorises expenditure *beyond* the customer's separately authorised limits", which implies spending *within* limits may be delegated. That sits badly with the hybrid model (third-party expenditure "separately authorised") and the calendar rule ("additional expenditure ... its own approval").
**Corrected wording (replace clause 8, and clause 3's last sentence):**
> 8. **What a delegation never covers.** It never replaces an exact-item confirmation required, at the time of the act, by the Constitution, a governing standard or a Founder decision in force. It never lifts, and is never evidence to lift, a sandbox, publication or kill-switch guard (including `PublishSandboxOnly` and any `SandboxGuard`); only the Founder lifts a guard, by that guard's own recorded act. It never covers an irreversible act, expenditure, a financial transaction, communication to a minor, or any act in a minor's or an investor's engagement, unless the Founder lists that class of act in writing as eligible. It never overrides a Permission Engine or Constitutional Engine refusal.
> 3 (last sentence). It never authorises expenditure. Expenditure is authorised only by the customer's separate spending authorisation and, where required, exact-item confirmation.

### 4.4 Title and the draft's own questions
- [C] "Authority is not a feature. Authority is not a setting. Authority is not a default." (Article III L123-L127). [A] "Bounded Delegated **Authority**" invites the reading that a customer setting creates authority. What the customer actually delegates is the *per-act confirmation* inside a licence that stays licensed by evidence. Suggested title: **Bounded Standing Confirmation (delegated confirmation)**, with clause 1 stating it "is not authority and never raises the licence".
- Draft question 1 (A-001): [A] I still advise treating it as triggering, because the cost is small while Rule F is unused, and a first customer need is the natural moment to disclose.
- Draft questions 2 and 4: [A] the default-deny list in the clause 8 wording above answers them; eligibility is by the Founder's written listing, so a class never becomes eligible by drift.

---

## Q5. Does the calendar rule (decided today) need a constitutional amendment?

**Verdict [A]: No, as decided. It is per-act confirmation of a named item and sits inside existing authority.** It needs an amendment only if it ceases to be that.

**Why it needs none.**
- [C] The rule: a customer-approved calendar item counts as per-item confirmation when it identifies "the exact content and approved version, the channel and destination, and the publication timing"; it applies only to that item and version (file 01 L67; design roadmap `strategy/FOUNDER-DESIGN-ROADMAP-2026-12-21-engagement-and-skill-packets.md` L374 and decision log L412).
- [C] The Constitution has no per-act confirmation rule for such acts (my earlier review, finding 4); the requirement is the AI-Native rule 6 [R], a Class 3 standard the Founder may define. The rule does not raise the licence (Articles III, IV; L471), does not touch override (L325, L469), and keeps ADR-069's guard in force (ADR-069 section 3). [A] An approval of one named item is the customer's own act as the rights-holder; it satisfies the standard. It is not a grant.

**What the rule must still preserve [A]** (these are conditions, not new law):
1. The approver is the customer or an Authorized Representative, never the professional or the platform (Article VII L263-L265).
2. Approval is **version-bound** (a digest or version identifier). Any change after approval voids it. Avoid a "non-material change" exception decided by the professional, which would let the professional approve itself.
3. The calendar's approval is **re-checked at execution time**. A withdrawn approval, an Emergency Stop, an override, or a suspended or expired licence (Article III L133-L137) stops a scheduled publication. Customer override is "at any time" (L325).
4. It never satisfies **A-005**: approving content that reflects a changed Creative Standard Profile is "not merely approv[ing] a piece of content" (L841); that acknowledgement needs its own act.
5. Publication outside the approved timing, to another destination, with extra spend, or with a replaced asset needs a new approval (as decided).
6. `PublishSandboxOnly` and the other guards apply independently, whatever is approved.

**What would turn it into something needing an amendment [A].** Any of these makes it a standing authority (Rule F) or a change to a Floor or right:
- one approval covering **more than the named item and version** (a series, a recurring rule, "everything on the calendar", future versions);
- an approval that **survives** withdrawal, Emergency Stop, override or licence suspension;
- approval **deemed, defaulted, pre-selected, inferred from silence, or bundled** into a package or commercial term (Article IX L385);
- approval given by anyone other than the rights-holder, or by the professional;
- use of it to **lift a guard** or to cover **expenditure**, or to satisfy A-005 or another requirement that demands a different act;
- a later standard that relaxes exact-item confirmation for acts that the calendar rule now protects.

---

## Q6. Do Amendment 001 or 002 trigger the A-001 procedure?

**Verdict [A]: Amendment 001: not on its face, except the A001.4 purge clause, which touches the Article XI floor. Amendment 002: arguable, and there is one real risk in "effective on ratification" for existing customers.**

### 6.1 The test
[C] A-001 applies to amendments that "reduce rights, alter Constitutional Floors, or expand platform commercial authority" (`CONSTITUTION.md` L746). The four steps are disclosure, a 90-day wait, prospective-only effect and a 90-day penalty-free termination window (L747-L752). Each ratified amendment says it "extends, does not modify" an Article (001 L12; 002 L12).

### 6.2 My view of file 05's analysis (`05-...md` L14-L23)
| Trigger | Amendment 001 | Amendment 002 | My view |
|---|---|---|---|
| Reduces a right | No. A001.6 and A001.3 extend (A001 L56-L59, L76-L78) | **Arguable, and stronger than file 05 says** | File 05 rests on A002.4's consent. I add: Article IX gives "the right to full transparency of digital professional behavior within their engagement" (L323), but A002.6 records `derivation_source` as engagement *type, not customer identity* (A002 L94-L103), so a customer cannot see what was derived from their work. [A] That is a narrower transparency than before |
| Alters a Floor | **Possibly via A001.4** (L67): "Retention by WAOOAW beyond the contractual retention period is prohibited" can be read as a transfer (custody moves) rather than deletion, so I put it as *possible* | **Yes via A002.3** (L66-L67): "Purged from WAOOAW systems" is a plain deletion of Customer Evidence Ledger content, against L473 | Agree with file 05 for 002. For 001 the conflict is milder but real. Both fall under Route A (draft 03) |
| Expands platform commercial authority | No | **Arguable.** A002.1-A002.2 allow professional-scope knowledge, derived from customer work, to accumulate in a ledger the Professional owns, from which the platform sells | Agree with file 05. Note [C] Article VI says the PEL "does not contain ... customer outcomes" (L233), yet A002.3 permits "statistical observations" (A002 L75). Statistics about outcomes are close to that line |

[A] A point file 05 does not make: even if A-001 is not triggered, **Founder Duty L451** ("Must make every constitutional change transparent to all participants") still applies to a change that takes effect at once. The 90-day wait is one protection; transparency is a separate duty.

### 6.3 The risk in "effective on ratification" [A]
1. **Existing customers.** Amendment 002 lets a professional derive knowledge from a customer's raw data into its own ledger. A customer who signed before 2026-12-21 signed on terms that did not say so. A-001 step 3 ("no retroactive effect on existing Employment Contracts", L750) exists for exactly this. [R] Nothing in the files shows any real customer exists yet; file 05 L7 itself says this was not checked. File 05 L33 notes the planned features are default-off, so the exposure today is small, but it begins the day derivation goes live.
2. **A standing conflict, not a settled one.** Making Amendments 001 and 002 effective now also makes A001.4 and A002.3 (purge) effective now, while L473 (no deletion) is unchanged until Route A. Under L583 and L711 the text governs. A contract that ends will put the platform in breach one way or the other. File 03 section 5 (L60) says the purge is not authorised; the Amendment 002 header, unlike Amendment 001's (L8), does not say its purge row is reconciled separately.
3. **The gap period.** Any work between 2026-07-27 and 2026-12-21 that relied on them rested on records the Founder does not recall. The ratification header now says so (good), and the earlier record is superseded, not erased (consistent with Article VII L267 and Founder Duty L447).
4. **Review.** The characterisation "not treated as triggering" is the Founder's reading of A-001. It stays open to the Right of Review (Article XII). The Amendment 002 header already notes the Analyst "has not ruled"; this review is my advisory view, not a ruling.

### 6.4 Smallest corrections (advice, not a reversal)
Keep both amendments ratified and effective as constitutional text. Then:
1. **Prospective-only scope for Amendment 002's derivation permission.** Record: "Derivation of knowledge into a Professional Experience Ledger under A002.1 to A002.4 applies to engagements under Employment Contracts made or renewed on or after 2026-12-21. For earlier contracts it applies only after the customer has been told and 90 days have passed or the customer has accepted it in writing." This keeps today's effectiveness, restores A-001 step 3, and costs nothing while features are default-off.
2. **Interim rule for purge.** Add one sentence to the Amendment 002 header, as Amendment 001's header already has: "Its purge provisions (A002.3) and Article XI are reconciled separately; until then no purge of ledger evidence is performed except where applicable law requires it (Amendment A-004)." (Consistent with the Founder's instruction not to change WC-213 behaviour.)
3. **A short notice** to participants of both ratifications (Founder Duty L451). No waiting period is needed for the notice itself.
4. **Optional:** change "The Constitutional Analyst has not ruled on that reading" to cite this review, so the record is accurate. Any such edit needs the Founder's authorisation (they are constitutional chapters).

---

## Claims C-001, C-048, C-060: where defined

| Claim | Defined at | Type, status | Note |
|---|---|---|---|
| C-001 | `knowledge/claims/C-001.md` (index `knowledge/index.md` L17) | LAW, RATIFIED | "Human override ... absolute, unconditional ... architecturally guaranteed". Source: Article IX and Article XI. Includes a mobile Emergency Stop note: no offline queuing of CE-gated actions |
| C-048 | `knowledge/claims/C-048.md` (index L114) | LAW, RATIFIED (2026-07-09 per index) | Information Non-Exploitation: expertise only for the customer's benefit. Applies above the Decision Space |
| C-060 | `knowledge/claims/C-060.md` (index L126) | PLATFORM_INTEGRITY + PRIVACY (index says LAW), RATIFIED 2026-07-13 | Minor Student Protection: no biometric or camera data; no commercial contact with the minor; parent's unconditional Emergency Stop (250ms); data minimisation; full deletion within 72 hours on a parent's request. Cited in `constitution/GENESIS.md` L1374-L1375 |

[C] The claims are not in `CONSTITUTION.md`; the repository keeps them in `knowledge/`. [A] Two points for the Founder: (a) the index lists C-001 to C-008 as drawn from the Constitution itself (`knowledge/index.md` L178), and C-007 repeats L473 as LAW; (b) C-078 cites "C-063 (Right to Erasure)", but `knowledge/claims/C-063.md` is Data Minimisation (PII redaction), not an erasure right. The claim that actually requires erasure is C-060 (minors only). The naming should be checked before anyone relies on "C-063" for erasure. [R] I did not read C-078 in full.

---

## Limits of this review

- **Not legal advice.** I did not assess the Digital Personal Data Protection Act 2023, GDPR or any other law, nor whether the 72-hour deletion, a legal hold, hashes kept as proof, or audit entries holding personal data are lawful. A legal review (file 03 L29) remains necessary and separate.
- Not verified: whether a Founder primary record of the July 2026 ratifications exists outside the repository; how many real, non-synthetic customers exist; whether any Employment Contract has been signed; the AI-Native standard (rule 6), which I did not read; the code, flags, WC-213 or WC-174 behaviour; ADR-070 and ADR-069 decision 6 (not assessed, as instructed).
- ADR-044 and ADR-069 were read only in the cited ranges. C-078 and C-063 were read only in their opening lines.
- Quoted line numbers are from the files as they stand on branch `ib/224/constitutional-proposal-package` on 2026-12-21; re-check if they change.
- I did not assess commercial, security or product merit. I did not review the decision register (file 00 section 4).
- This is advisory. The Founder ratifies, amends, declines or interprets. No file other than this review was created or changed.
