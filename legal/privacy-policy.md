# Privacy Policy

**Platform:** WAOOAW (waooaw.com)
**Data Fiduciary:** DLAI Satellite Data (OPC) Pvt Ltd
**CIN:** U62090PN2024OPC230499
**Registered Address:** C8, Everest Heights, Park Road, Viman Nagar, Pune 411014, Maharashtra, India
**GSTIN:** 27AAKCD8188R1ZH
**Effective Date:** 2026-07-18
**Version:** 1.0
**Language:** English (Hindi version available on request)

---

## 1. Introduction

DLAI Satellite Data (OPC) Pvt Ltd ("**DLAISD**", "**we**", "**us**", "**our**") operates the WAOOAW platform ("**Platform**") at waooaw.com. WAOOAW enables individuals and organisations ("**Data Principals**", "**you**") to engage and employ autonomous AI professionals ("**WaooaW Experts**") for business services including digital marketing, agricultural advisory, trading analysis, and private tutoring.

This Privacy Policy describes how we collect, use, store, share, and protect your personal data in accordance with the **Digital Personal Data Protection Act, 2023 (DPDPA)**, the **Information Technology Act, 2000**, the **Information Technology (Intermediary Guidelines and Digital Media Ethics Code) Rules, 2021**, and all applicable Indian laws.

By registering on or using the Platform, you consent to the practices described in this Policy. If you do not agree, please discontinue use.

---

## 2. Data We Collect

### 2.1 Data You Provide Directly

| Data | Purpose | Retention |
|---|---|---|
| Name (display name) | Account identification | Duration of account + 3 years |
| Mobile phone number | WhatsApp agent delivery (ADR-023); account OTP verification | Duration of account + 3 years |
| Email address (optional) | Billing invoices; account recovery | Duration of account + 3 years |
| Business name | Agent personalisation; market research | Duration of account + 3 years |
| Professional domain (dental, farming, trading, etc.) | Agent skill configuration | Duration of account + 3 years |
| Language preference | Platform localisation | Duration of account |
| Payment details | Processed exclusively by Razorpay; not stored by DLAISD | Razorpay retains per their policy |
| GST number (if business) | GST-compliant invoicing | 8 years (GST Act requirement) |

### 2.2 Data Collected Automatically

| Data | Purpose | Retention |
|---|---|---|
| Device type, OS, browser | Platform optimisation; security | 12 months |
| IP address | Fraud detection; geolocation for language defaults | 90 days |
| Session activity logs | Evidence records (constitutional requirement); debugging | 3 years |
| Agent conversation transcripts (WhatsApp + portal) | Service delivery; improvement | Duration of subscription + 90 days |
| Platform usage patterns | Service improvement (anonymised after 90 days) | 90 days (identifiable); indefinite (anonymised) |

### 2.3 Data from Third Parties

When you authenticate via Google, Facebook, or Apple:

| Source | Data received | Used for |
|---|---|---|
| Google OAuth | Name, email, profile picture (if consented), locale | Account creation; language default |
| Facebook Login | Name, email (if available), locale | Account creation |
| Apple Sign In | Name, email or relay address | Account creation |

We do not receive passwords from any OAuth provider. Profile pictures are used only with your explicit consent (you will be asked at the time of OAuth login).

### 2.4 Data from Your Connected Social Accounts (YouTube and Google API Services)

You may connect your YouTube channel so that your WaooaW Expert can see how your videos perform. This is separate from signing in, and it happens only when you choose **Connect YouTube** and approve Google's consent screen.

| What we access | Why | What we keep |
|---|---|---|
| Your channel name and channel identifier | To show which channel is connected | The name and identifier, until you disconnect and ask for deletion |
| Your latest videos: title, publish date, a short excerpt of the description, and view, like and comment counts | To show you the connection works and to let your Expert report how your videos perform | Shown to you when you press Test connection; not stored by the connection itself |
| A long-lived access key issued by Google (a refresh token) | To read the above again without asking you to sign in each time | Held only in our private secret store (Azure Key Vault). It is never shown to you, to your Expert or to any AI model, and never written to our logs or database |

Today we request only the read-only YouTube permission (`youtube.readonly`), so this connection can view but cannot post, edit, delete or comment on anything on your channel. If WAOOAW later offers posting to YouTube, it will be a separate permission that you approve at that time, and it will publish only content you have approved.

WAOOAW's use and transfer to any other app of information received from Google APIs will adhere to the [Google API Services User Data Policy](https://developers.google.com/terms/api-services-user-data-policy), including the Limited Use requirements. In particular:

- We use YouTube data only to provide and improve the features you can see: showing your connection, and reporting on your own videos' performance.
- We do not sell YouTube data, and we do not share it with other parties except the service providers that run WAOOAW for us under confidentiality terms, or where the law requires.
- We do not use YouTube data to train generalised AI or machine-learning models, and we do not use it for advertising.
- No person at WAOOAW reads your YouTube data unless you ask for support, it is needed to investigate abuse, or the law requires it.

By using YouTube features you also agree to be bound by the [YouTube Terms of Service](https://www.youtube.com/t/terms) and the [Google Privacy Policy](https://policies.google.com/privacy).

**Disconnecting.** You can disconnect YouTube at any time from the Connections page. We then delete the stored access key and ask Google to withdraw the permission. You can also remove WAOOAW's access yourself at [Google permissions](https://myaccount.google.com/permissions). To have the remaining channel name and identifier deleted, use the data deletion process in Section 8.3 of this Policy.

### 2.5 Your Other Connected Social Accounts (Facebook, Instagram and LinkedIn)

You may also connect a Facebook Page (which also lets WAOOAW read the Instagram business account linked to it) and a LinkedIn profile. Each is a separate choice that you make on the provider's own consent screen, and you can disconnect it at any time.

- **What we read:** the latest posts with the counts the platform gives us (for example likes, comments and shares), so your WaooaW Expert can report how your posts perform. We keep these numbers in a bounded record for 90 days and then delete them.
- **What we post:** only content that you have approved, at the time you approved, and never while your relationship with your WaooaW Expert is under Emergency Stop.
- **Your access key:** held only in our private secret store. It is never shown to you, your Expert or any AI model, and never written to our logs or database. We check it daily and, where the platform allows, renew it before it ends. If the platform stops accepting it, we tell you once and ask you to reconnect.
- **Limits:** we stay within each platform's published usage limits.

---

## 3A. The Three-Ledger Model — Your Constitutional Ownership

The WAOOAW platform is governed by a constitutional framework that defines three independent data ledgers. Understanding these is essential to understanding your rights.

**1. Your Customer Evidence Ledger (You own this)**
This ledger contains everything your WaooaW Expert has observed, done, and reported within your engagement — every conversation, action, KPI measurement, and business outcome. This ledger is **private and exclusively yours**. DLAISD has no right to access it without your explicit authorisation. No other customer, WaooaW Expert, or WAOOAW employee can access it. This constitutional isolation is enforced at the database layer (Row-Level Security), not merely at the application layer — it cannot be disabled by any configuration or commercial pressure.

**2. The Constitutional Audit Ledger (Platform-owned, immutable)**
This ledger records constitutional events only — authority grants, scope changes, Emergency Stop events, policy decisions. It is **immutable by constitutional mandate (C-007)**: no record in this ledger may ever be modified or deleted by any party, including DLAISD, its employees, or by a customer data deletion request. This is a Constitutional Floor — not a policy choice. The immutability of this ledger is what makes WAOOAW's trust model provable. You may request a read-only export of constitutional events related to your account at any time.

**3. The Professional Experience Ledger (WaooaW Expert-owned)**
This ledger belongs to the WaooaW Expert's professional identity. It records verified experience and accumulated trust — not your personal data. It does not contain any data from your Customer Evidence Ledger.

**No ledger may be merged with another. No stakeholder may access another's ledger without explicit constitutional authorisation.**

---

## 3B. Our Non-Exploitation Commitment (C-048)

Your WaooaW Expert possesses expertise you hired it for — domain knowledge, market data, platform intelligence. This information asymmetry is the source of its value. It is also the source of its greatest potential harm. We make the following unconditional commitment:

> **Your WaooaW Expert will never use its information advantage over you to benefit DLAISD, itself, or any third party at your expense.**

Specifically, this means:
- Your WaooaW Expert will never recommend a higher-tier subscription when a lower tier would serve your goals equally well
- Your WaooaW Expert will never continue executing a strategy it has reason to believe will not achieve your business outcome, without disclosing that assessment to you first
- Your data and business intelligence will never be used to serve a competitor or to derive commercial advantage for WAOOAW beyond the subscription fee you have paid

This commitment is constitutionally enforceable (C-048). Violation of this principle by any WaooaW Expert is a constitutional event, not merely a service complaint.

---

## 3. Legal Basis for Processing (DPDPA 2023, Section 4–7)

We process your personal data on the following grounds:

| Ground | Applicable processing |
|---|---|
| **Consent (Section 6)** | Profile picture storage; marketing communications; analytics cookies |
| **Contractual necessity** | Account creation; service delivery; billing |
| **Legal obligation** | GST invoicing and records; POCSO mandatory reporting (if triggered); IT Rules 2021 compliance |
| **Legitimate use — employment** | Agent activity logs required to perform the contracted service |
| **Legitimate use — legal proceeding** | Data preservation when required by court order or regulatory authority |

You may withdraw consent at any time (see Section 8). Withdrawal of consent will not affect the lawfulness of prior processing.

---

## 4. How We Use Your Data

We use your personal data solely for the following purposes:

1. **Service delivery** — operating and personalising your WaooaW Expert professional
2. **WhatsApp communication** — delivering agent advisories, alerts, and progress reports
3. **Account management** — authentication, billing, subscription management
4. **Legal compliance** — GST invoicing, regulatory reporting, mandatory disclosures
5. **Security** — fraud detection, abuse prevention, constitutional compliance testing
6. **Platform improvement** — anonymised, aggregated usage analysis (never individual profiling)
7. **Referral programme** — tracking referral credits on your account

**We do not:**
- Sell your personal data to any third party
- Use your data to train AI models that are sold or licensed externally
- Profile you for advertising purposes outside the WAOOAW platform
- Share your data across tenant boundaries (your data is isolated to your account)

---

## 5. Data Sharing

We share your data only in the following circumstances:

### 5.1 Service Providers (Data Processors)

| Processor | Purpose | Data shared | Location |
|---|---|---|---|
| Razorpay | Payment processing | Name, email, phone, subscription details | India |
| Microsoft Azure | Cloud infrastructure, AI inference | Encrypted account + session data | India (Pune region) |
| Meta (WhatsApp Business API) | Agent message delivery | Phone number, message content | Global (Meta infrastructure) |
| Keycloak (self-hosted) | Identity and authentication | Name, email, OAuth tokens | DLAISD Azure infrastructure |
| MSG91 | SMS OTP fallback | Phone number, OTP | India |

All processors are contractually bound to process data only as instructed by DLAISD, to implement appropriate security measures, and to not sub-process without prior written consent.

### 5.2 Legal Disclosure

We may disclose personal data when required by:
- A valid court order or judicial process
- A statutory authority or law enforcement agency with lawful authority
- The Data Protection Board of India
- Mandatory reporting under the **POCSO Act, 2012** (CSAM detection — see Section 11)

### 5.3 Business Transfer

In the event of a merger, acquisition, or sale of assets, your data may be transferred to the successor entity. We will notify you via email or prominent in-platform notice at least 30 days before any such transfer, and you will have the right to delete your account.

---

## 6. Children's Data (DPDPA 2023, Section 9 | C-060)

The WAOOAW Private Tutor service ("WaooaW Expert Private Tutor") serves students aged approximately 10–15 years (Class 5–10, CBSE/ICSE/State boards).

**We apply the highest tier of data protection for minor students:**

1. **Verifiable parental consent** is required before any personal data of a minor student is collected or processed. The parent or legal guardian is the contracting party — not the student.
2. **No camera or biometric data** is collected from students at any time. Learning intelligence is derived from interaction signals only (response latency, answer patterns, message content).
3. **No commercial communication** is directed to the student. All billing, pricing, subscription, and commercial information is shown to the parent portal only.
4. **Student session data** (conversation transcripts, performance records) is retained for the duration of the subscription and deleted within 7 days of subscription termination, unless the parent explicitly requests earlier deletion.
5. **Parent Emergency Stop** authority over all student sessions is unconditional and architecturally guaranteed (≤250ms response time).
6. **CSAM detection** — If any content associated with an account serving minors is classified as Child Sexual Abuse Material (CSAM), we are legally obligated under Section 67B of the IT Act, 2000 and the POCSO Act, 2012 to: immediately terminate the session, preserve evidence as required by law, report to the National Center for Missing & Exploited Children (NCMEC) and the CBI Cyber Crime Division, and flag the account for review. This obligation is not waivable by any instruction.

---

## 7. Data Retention

| Category | Retention period | Basis |
|---|---|---|
| Active account data | Duration of account | Contractual necessity |
| Closed account data | 3 years after closure | Legal obligation (Consumer Protection Act 2019) |
| GST invoices and billing records | 8 years | GST Act, 2017 — mandatory |
| Constitutional audit records (evidence ledger) | 7 years | IT Act 2000 Section 7A (electronic records) |
| Security and fraud logs | 90 days | Legitimate interest |
| Trial session data (unconverted trials) | 7 days after trial end | DPDPA data minimisation |
| Minor student session data | Duration of subscription + 7 days | C-060; DPDPA Section 9 |
| Anonymised usage analytics | Indefinite | No personal data retained |

You may request earlier deletion of your data (see Section 8.3). Deletion requests will be processed within 72 hours for most data categories. GST and audit records cannot be deleted before their statutory retention period.

---

## 8. Your Rights (DPDPA 2023, Section 10–13)

As a Data Principal under the DPDPA 2023, you have the following rights:

### 8.1 Right to Access (Section 10(a))
You may request a summary of the personal data we hold about you and the purposes for which it is being processed. We will respond within **7 working days**.

### 8.2 Right to Correction and Erasure (Section 10(b)–(c))
You may request correction of inaccurate personal data or erasure of data that is no longer necessary. We will process correction requests within **72 hours** and erasure requests within **7 working days**.

**Important constitutional carve-out:** Records in the **Constitutional Audit Ledger** (constitutional events: authority grants, scope changes, Emergency Stop events) **cannot be deleted** by any party, including DLAISD or by customer request. This is mandated by C-007 (Constitutional Floor — ledger immutability). These records exist to protect you — they are the proof that your WaooaW Expert acted within its authorised scope. GST billing records cannot be deleted before their statutory 8-year retention period (GST Act, 2017).

### 8.3 Right to Audit Your Evidence Ledger (Article IX, WAOOAW Constitution)
You have the constitutional right to audit your Customer Evidence Ledger completely and at any time. This means you may request a full export of all records related to your WaooaW Expert's activities — every action taken, every conversation, every KPI recorded — in a portable, machine-readable format. We will provide this export within **5 working days** of request. This right exists independently of DPDPA and cannot be waived.

### 8.4 Right to Data Portability (Article IX, WAOOAW Constitution)
You have the constitutional right to receive your Customer Evidence Ledger in a portable format (JSON/CSV) to transfer to another service or for your own records. Contact technology@dlaisd.com to request. We will respond within **7 working days**.

### 8.5 Right to Know Authority Level (Article IX, WAOOAW Constitution)
You have the constitutional right to know the current authority level of every WaooaW Expert you have hired at any time. This information is always visible in your account portal under each WaooaW Expert's Scope Card.

### 8.6 Right to Grievance Redressal (Section 10(e))
You have the right to a prompt, fair, and reasoned response to any grievance. Contact the Grievance Officer (Section 14).

### 8.7 Right to Withdraw Consent (Section 6(4))
You may withdraw consent for processing based on consent at any time through Settings. Some services may not be available after withdrawal of necessary consent.

**To exercise any right**, contact: **technology@dlaisd.com**

---

## 9. Cookies and Tracking

### 9.1 Cookies We Use

| Cookie type | Purpose | Consent required |
|---|---|---|
| Session cookies | Authentication (JWT); keep you logged in | No — strictly necessary |
| Security cookies | CSRF protection; fraud prevention | No — strictly necessary |
| Preference cookies | Language, theme (dark/light mode) | No — functional |
| Analytics cookies (optional) | Anonymous usage patterns (Google Analytics or equivalent) | **Yes — opt-in only** |

### 9.2 Cookie Consent
On your first visit, a non-intrusive banner will ask for consent to analytics cookies. You may change this preference at any time in Settings → Cookie Preferences. Declining analytics cookies does not affect your use of the Platform.

### 9.3 Do Not Track
We respect browser Do Not Track (DNT) signals. When DNT is enabled, analytics cookies are not set regardless of consent preferences.

---

## 10. Data Security

We implement the following security measures:

- **Encryption in transit**: TLS 1.3 for all connections
- **Encryption at rest**: AES-256 for all databases and backups
- **Tenant isolation**: Row-Level Security (RLS) on PostgreSQL — your data is physically isolated from all other customers at the database layer
- **Authentication**: Keycloak OAuth 2.0; JWT RS256; mTLS between internal services
- **AI input sanitisation**: All inputs processed by AI are scanned for prompt injection attacks (OWASP LLM Top 10)
- **Access control**: Principle of least privilege; no individual employee has unrestricted access to production data
- **Constitutional audit ledger**: Immutable, append-only record of all consequential actions

### 10.1 Data Breach Notification

In the event of a personal data breach that is likely to result in risk to your rights, we will notify you via the registered email or phone number within **72 hours** of becoming aware of the breach. We will also notify the Data Protection Board of India as required by law.

---

## 11. Cross-Border Data Transfer

Your data is primarily stored on Microsoft Azure infrastructure in the **India (Pune) region** (West India). Some data may be processed by third-party service providers (Meta, Razorpay, MSG91) that operate globally.

Where data is transferred outside India, we ensure that:
- The recipient country provides adequate protection, or
- Appropriate contractual safeguards (Standard Contractual Clauses or equivalent) are in place

We do not transfer data to countries without adequate protection unless required by law.

---

## 12. WhatsApp Communication

Where you use the WAOOAW platform via WhatsApp:

- Your phone number and message content are processed by Meta Platforms (Facebook Ireland Limited) as the operator of WhatsApp. Meta's processing is governed by their Privacy Policy (whatsapp.com/legal/privacy-policy).
- DLAISD processes your WhatsApp messages solely to deliver the contracted WaooaW Expert service. Message content is stored as agent session data per Section 2.2 above.
- You may opt out of WhatsApp communication at any time by sending "STOP" to the WAOOAW WhatsApp number or by updating notification preferences in your account Settings.

---

## 13. Grievance Officer

In accordance with the DPDPA 2023 (Section 13) and the IT (Intermediary Guidelines) Rules 2021 (Rule 3(1)(c)), we have appointed a Grievance Officer:

```
Grievance Officer:  Yogesh Khandge
Organisation:       DLAI Satellite Data (OPC) Pvt Ltd
Email:              yogesh.khandge@dlaisd.com
Response time:      Within 30 days of receipt of grievance
```

If you are not satisfied with the Grievance Officer's resolution, you may approach the **Data Protection Board of India** established under the DPDPA 2023.

---

## 14. Changes to This Policy

We may update this Privacy Policy from time to time. When we do:

- We will update the "Effective Date" at the top of this document
- For material changes, we will notify you via in-platform notification and registered email at least **15 days** before the change takes effect
- Your continued use of the Platform after the effective date constitutes acceptance of the updated Policy

---

## 15. Contact

For all privacy-related enquiries:

**Technology & Data Privacy:**
technology@dlaisd.com

**Customer Support:**
customersupport@dlaisd.com | +91 8888912344 (WhatsApp + voice)

**Registered Office:**
DLAI Satellite Data (OPC) Pvt Ltd
C8, Everest Heights, Park Road, Viman Nagar, Pune 411014
Maharashtra, India

---

*This document is available in Hindi on request. Write to technology@dlaisd.com.*

*© 2026 DLAI Satellite Data (OPC) Pvt Ltd. All rights reserved.*
