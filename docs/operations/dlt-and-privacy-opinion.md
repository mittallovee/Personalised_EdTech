# Two outside steps for the owner: DLT (SMS OTP) and the lawyer's privacy opinion

> **Set aside by the owner on 2026-12-21 (M13-D16): neither step is needed now.** Kept in case student accounts or SMS come back.
>
> Status: **research done 2026-12-21** by a second AI (Codex, `gpt-6.3-astra`, live web search), then spot-checked by Claude
> against two official pages (marked ✔). Everything else is **not verified**: fees and rules change, so confirm on the portal
> before paying. Not legal advice. Related: M13 note (M13-D10, 13k), [privacy-review-dpdp.md](../product/privacy-review-dpdp.md) (K-15), B-03.

Words: **DLT** is the register where a business records its identity, sender name and each SMS wording before Indian carriers deliver
its messages. An **OTP** is a one-time code sent by SMS. **Data fiduciary** is DPDP's word for whoever decides why and how personal data is used.

## A. SMS OTP: the DLT steps (B-03; needed only for 13k, the real sender)

Register **once**, on one operator's portal; it then works across networks. Order:

1. **Documents** (company: PAN, certificate of incorporation or GST, address proof, ID and authorisation letter of the signer, working email and phone, website
   as brand evidence; a proprietorship uses the proprietor's PAN plus GST/Udyam/shop licence).
2. **Choose an SMS vendor and open an account** (see below); they will help with the next steps.
3. **Register as a Principal Entity** on an operator portal: Vi (`vilpower.in`), Jio (`trueconnect.jio.com/dlt`), Airtel (`dltconnect.airtel.in`), BSNL or Tata.
   Fee **₹5,000 non-refundable, about ₹5,900 with GST** ✔ (Vi's FAQ states ₹5,000 and a check within **72 working hours** ✔). Some vendors say the ₹5,900 renews yearly: confirm on your invoice.
4. **Register the sender name (header)**, six letters tied to your brand; the operator adds a prefix and a type suffix (`-S` service, `-T` transactional).
5. **Register the OTP template**: fixed wording with one number variable, e.g. `Your <brand> login OTP is {#num#}. Valid for 5 minutes. Do not share it with anyone.`
   Placeholder syntax differs by operator. TRAI's 2025 direction asks for tagged variables and no more than three. Keep it OTP-only (no marketing text).
6. **Bind your entity to the vendor** (the vendor gives you its telemarketer ID; you approve the link on the portal). Since 11 Dec 2024 messages with an undefined chain are rejected.
7. **Test on Jio, Airtel and Vi numbers**, then give me the vendor's API key through the app's key screen or the server, never in chat.

Classification: TRAI's rules call login OTPs to existing users **Service** messages; Vi's own manual lists them as **Transactional**. Ask the portal which to pick.

**Vendors (published prices 2026-12-21, per SMS before GST; not verified by me):** Fast2SMS ₹0.11–0.25 (cheap rate needs a large recharge), MSG91 ₹0.18–0.25,
2Factor ₹0.12–0.17, Authkey ₹0.145–0.30, Twilio about US$0.083. Codex's pick for a small start: **Fast2SMS** (free DLT help, low entry); MSG91 if you want
the vendor to run more of the OTP flow. Rough cost: ₹5,900 once plus about ₹295 per 1,000 OTPs. Expect **one to two weeks** in all.
The app builds against a small `SmsSender` interface with a pretend sender first (M13-D10), so any vendor can be plugged in later.

## B. The lawyer's confirmation of the privacy review (K-15)

- **Who:** an Indian advocate or small firm in **technology and data-protection law** with SaaS and children's-data experience. Ask your accountant or company secretary
  for names and get **fixed-fee quotes from three**. Codex found one published schedule (Datalex): 30-minute call ₹1,500, **signed 3–5 page opinion ₹8,000–12,000**,
  longer memo ₹15,000–25,000 (a single provider's list, not a market average). Budget **₹8,000–25,000**.
- **Send:** the privacy review draft, what each kind of user does, a list of the data you hold, a data-flow picture, hosting (AWS, US region, backups), every outside
  service (AWS, AI providers, SMS vendor, email), what is sent to AI models, retention and deletion rules, any existing privacy notice or contracts, and screenshots of
  sign-up and deletion. **Never send real passwords, keys or student records.**
- **Ask (paste into the email):**
  1. Who is the data fiduciary and who the processor: the coaching, or us? What contracts?
  2. Which processing needs consent, and what notices and withdrawal must we offer?
  3. Under-18 students: how to get verifiable parental consent; may the coaching do it for us; any education exemption?
  4. May Indian users' data sit in AWS US and go to US AI providers?
  5. How long must or may we keep accounts, results, files, logs, backups; deletion deadlines?
  6. Breach reporting (individuals, the Board, CERT-In): who and by when?
  7. Do we need a grievance officer, and what must we publish?
  8. What is needed before a **teacher-only** launch, and what more before **any student data**, split into what applies now and what starts later?
- **Dates (✔ PIB, 14 Nov 2026):** the consent-manager part of the DPDP Rules started **13 Nov 2026**; the main duties on fiduciaries (notices, security, breach,
  children, retention, transfers) are scheduled for **13 May 2027**. CERT-In's 2022 directions (6-hour incident reports, 180-day logs kept in India) apply already: ask the lawyer about them too, because of US hosting.
- **Practical idea from the research:** launch **teacher-only** first, and keep identifiable student data out (uploads, spreadsheets, AI prompts) until the opinion is in.
  This matches what the app does today: no student accounts until Phase 4.

**Email draft (fill the brackets):** "Dear [name], I run [company], an Indian SaaS that gives coaching institutes a question bank. We plan a teacher-only launch and later student accounts,
including minors, hosted on AWS in the US with third-party AI services. I have an internal privacy review and would like a signed written opinion under the DPDP Act 2023, the
DPDP Rules 2025 and other current Indian law, covering: fiduciary/processor roles, consent and notices, children's data, US hosting and transfers, retention and deletion, breach
reporting including CERT-In, grievance redressal, and what must be done before the teacher-only launch and before any student data. I can send the review, data-flow description,
vendor list, retention rules and security overview. Please quote a fixed fee, turnaround, GST, and whether one follow-up call is included. Regards, [name, company, phone]."

**What this changes in the build:** nothing until you have both answers. The switch for deleting originals (13c) stays off until the lawyer confirms; the real SMS sender (13k) waits for DLT approval.
