# Counsel Brief (Draft For The Founder To Send)

## 1. Record Control

| Field | Value |
|---|---|
| Document | `architecture/reference/components/dma-mesh-counsel-brief-draft.md` |
| Authoring office | Chief Solution Architect (Office 05) |
| Work Contract | WC-211 |
| Status | **DRAFT.** The Founder engages counsel and sends it (Founder action FA-1). This office gives no legal advice |
| Storage of the answer | A written memo from qualified counsel, kept **outside** the repository because it will hold privileged material. Record only a one-line decision and date in the Go / No-Go register and the relevant pack |
| Why now | The Digital Marketing Agent pilot, the media gateway and the owner alerts all depend on these readings. Until counsel answers, the platform applies the **stricter safe default** shown in each row |

## 2. One-Paragraph Background For Counsel

WAOOAW (DLAI Satellite Data (OPC) Pvt Ltd, Pune) is building an AI "digital marketing professional" for small Indian local
businesses. It reads public business information, drafts posts, replies and short media, and, only after the owner approves the
exact version, publishes through the owner's own connected Facebook, Instagram and Google accounts and sends WhatsApp messages. It
may also handle enquiries from the owner's customers. WAOOAW pays for any included advertising boost. A pilot with named owners
is planned. The agent is an AI and says so.

## 3. Questions, In Priority Order

"Interim default" is what the platform does until counsel answers. It is deliberately the stricter reading.

| # | Question for counsel | Why it matters | Interim default in force |
|---|---|---|---|
| 1 | **Reportable abuse material.** If automated scanning of AI-generated images flags suspected child sexual abuse material, what do POCSO (sections 19 and 20), IT Act section 67B and IT Rules 2021 Rule 3(1)(b) require of WAOOAW as an intermediary: who to report to, in what form and in what time? Is a foreign body (for example NCMEC) relevant to an Indian entity? | The platform must have a procedure before any generated asset is stored | Same-day manual triage by a designated officer; a report packet from metadata; the officer submits manually; nothing is automatic |
| 2 | **Preserving and viewing that material.** May or must the platform preserve the material itself for authorities, for how long, and who may lawfully view it? | Decides whether a sealed evidence store is needed | The platform never retains, copies, forwards or views the media; it keeps metadata and prompt text under hold |
| 3 | **Telling the owner.** What may be said to the owner or her account, and is there a tipping-off restriction? | The owner-facing message | "This request could not be completed and the account is under review"; relationship halted |
| 4 | **Legal hold against erasure.** Does a legal hold on the incident record override a data erasure request under the DPDP Act? | Conflicting duties | Hold stands; erasure deferred; counsel releases |
| 5 | **Labels on AI-generated media.** What does the IT Rules amendment in force from 20 February 2026 (G.S.R. 120(E)) require for AI images, video and audio (visible label, embedded metadata, persistence, no removal)? What do the ASCI guidelines due about 29 December 2026 add? | The label plan in the media gateway | Embedded provenance metadata on every generated asset; a visible persistent label on realistic video and audio and on any image with a person-like figure |
| 6 | **Likeness and voice.** What written, revocable consent is needed to generate or clone an ordinary person's face or voice (the owner's avatar, a model in a photo)? Any personality-rights issue beyond celebrities? | The avatar and voice features | No real person's likeness or voice without written, revocable consent; photoreal people are not generated in the first build |
| 7 | **DPDP consent and roles.** For messages WAOOAW's agent sends on behalf of a business to that business's own customers: who is the data fiduciary and who the processor; what consent wording, purpose limitation, withdrawal (STOP) and children's-data handling are required; when do the DPDP Rules (expected about May 2027) change this? | The inbox and consent design | Explicit, purposeful, withdrawable consent; a marketing message needs a live entry; an apparent minor always goes to the owner |
| 8 | **Retention.** Is life of the relationship plus 90 days acceptable for context, results and the improvement ledger? Google-derived data may be kept at most 30 days: may derived numbers be kept longer? | The ledger and benchmark store | Raw Google-derived data 30 days; derived numbers kept with their date and source |
| 9 | **Data leaving India.** Short clips are produced by a vendor in a US region. What disclosure and consent are needed, and is it permitted? | Whether clips run at all | Clips are off |
| 10 | **WhatsApp.** Does Meta's AI-provider clause (WhatsApp Business terms 4.7) allow a business's own number to be used by an AI agent through a partner? How should the owner approval digest be categorised (utility or marketing)? | The WhatsApp channel and its cost | Business-number messaging is parked; the digest is sent as a utility message only to the owner |
| 11 | **Automated replies to reviews and comments.** Is automated posting of replies to Google reviews and social comments allowed on the owner's behalf? | The reply executors | Replies are proposals the owner approves; never automatic |
| 12 | **Included advertising boost.** WAOOAW pays a small boost (about 300 to 500 rupees a month) from its own ad accounts and does not bill it. Does this fall under the agency-model duties WAOOAW has recorded for customer ad spend (segregation, visibility, pass-through, read access, data sovereignty, fixed fee)? What is the GST and TDS treatment of an included but unbilled boost? | The boost executors | Boost executors are not built; the working rule is to treat the boost as inside those duties for visibility and segregation |
| 13 | **Advertising claims.** Which claims are prohibited or restricted in the first pilot domain (beauty and personal care): guaranteed results, before-and-after, medical claims, age rules? | The claims rule set | A strict blocklist; borderline wording goes to the owner |
| 14 | **AI disclosure.** What must the agent say, and when, so that a customer knows she is dealing with an AI assistant? | The first reply of every conversation | The first reply states it is an assistant |
| 15 | **Customer-facing terms.** Wording for "nothing beyond the hire price unless you choose to top up", renewals, price protection during a contract and refunds, under Indian consumer and RBI e-mandate rules. | The terms and pricing screens | No customer price is published; terms are drafted after counsel |

## 4. What We Need Back

1. A written memo answering each row, with the section of law relied on and any open point.
2. For rows 1 to 3 and 12, a procedure the designated officer can follow, in plain steps.
3. A date by which each answer is expected, so the Founder can order the work.

## 5. Where These Come From

The questions are collected from the Go / No-Go register (media, WhatsApp, Razorpay rows), the Enterprise Architect session record
of 2026-12-10 (items L-1 to L-6), the decision record (FD-19, FD-21), the content safety ADR-061 (proposed) and the
build packs C, E, G, I, J, N. The pack and the register row to update when counsel answers are named in each.
