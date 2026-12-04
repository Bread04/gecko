# Privacy and consent: sending students' screens and voice to AI providers

Research for issue #5. Checked 2026-12-04 against the primary sources linked below.

> **Not legal advice.** This is a reading of public guidance by a non-lawyer, for planning. Before a
> public launch, or if NTU's ethics office or a lawyer says otherwise, their view wins.

## Short answer

1. **PDPA applies to Gecko-the-organisation** (whoever ships it and holds the AI keys), not to the
   student. Screen captures and voice recordings are personal data: they can show names, emails,
   faces, other people's messages, and a voice identifies the speaker.
2. **Consent from the student themself is valid at 16–17** under PDPC guidance (13–17 may consent if the
   notice is readily understandable to them). For a pilot run *through NTU*, NTU's ethics rules are
   stricter: under 21 and unmarried counts as a minor and **a parent or guardian must also consent**.
3. **Sending data to AI providers abroad is a transfer under PDPA s26.** The simplest lawful route for
   Gecko is the student's informed consent to the transfer, which only counts if Gecko gives a
   *written summary of how well the data is protected* in each destination. Anthropic's contract terms
   (no training on API data, 30-day deletion, a DPA) make that summary easy to write. DeepSeek's
   (stored in China, PRC law, training by default, no published retention period or API opt-out)
   make it hard to describe as "comparable protection".
4. **An NTU pilot with students needs ethics approval** (NTU-IRB or the School's ethics committee) before
   any student uses it. Screens and voice are identifiable, so Exempt review is unlikely; expect
   Expedited. NTU publishes weekly intake cut-offs but **no turnaround time**; plan for several weeks
   including CITI training, and confirm with the office.

## 1. Singapore PDPA

Sources: PDPC *Advisory Guidelines on Key Concepts in the PDPA* (rev. 2 June 2020) —
<https://www.pdpc.gov.sg/-/media/Files/PDPC/PDF-Files/Advisory-Guidelines/AG-on-Key-Concepts/Advisory-Guidelines-on-Key-Concepts-in-the-PDPA-(2-June-2020).pdf>;
Personal Data Protection Regulations 2021 — <https://sso.agc.gov.sg/SL/PDPA2012-S63-2021>.

The PDPA's nine main obligations (as summarised in Key Concepts) that touch Gecko:

| Obligation | PDPA section | What it means for Gecko |
|---|---|---|
| Consent | s13–17 | Get the student's consent before capturing screen/voice and sending it out. Withdrawal must be possible (s16). |
| Purpose limitation | s18 | Use captures only for tutoring; no reuse for e.g. ads or unrelated analytics. |
| Notification | s20 | Tell the student the purposes *on or before* collection. |
| Protection | s24 | Reasonable security for anything Gecko holds, including the local knowledge record and API keys. |
| Retention limitation | s25 | Do not keep captures/audio once the purpose is served. |
| Transfer limitation | s26 | Sending outside Singapore needs one of the routes below. |
| Accountability | s11–12 | Name a data protection officer contact, write and publish the policy. |

**Personal/domestic exemption.** Individuals acting in a personal or domestic capacity are outside the
PDPA's data protection provisions (Key Concepts, "Individuals acting in a personal or domestic capacity"). A student who installs Gecko with their *own* API key and keeps everything on
their own machine is arguably in that position. But in the planned set-up Gecko supplies the keys (the
SPEC says "key already set up") and so the Gecko team decides where data goes: the team is the
organisation, and the AI providers are processors ("data intermediaries") acting for it. Key Concepts
says an organisation stays responsible for data processed by its intermediary and should set out the
scope in a contract.

**Transfer limitation (s26, Regs 2021 r.10–11; Key Concepts §19.2–19.5).** An overseas transfer is lawful
if the recipient is bound by *legally enforceable obligations* giving protection comparable to the
PDPA: a law, a contract that names the countries, binding corporate rules, or an APEC CBPR/PRP
certification. Separately, the transferring organisation is taken to comply if, among others:

- the individual **consents to the transfer** — and to rely on this, the organisation should give "a
  reasonable summary in writing of the extent to which the personal data transferred ... will be
  protected to a standard comparable to" the PDPA (Key Concepts §19.5(a), fn. 38); or
- the transfer is necessary to perform a contract with the individual.

The PDPC has found breaches where no such contract existed (e.g. *Supernova* [2022] SGPDPC 7 —
<https://www.pdpc.gov.sg/-/media/files/pdpc/pdf-files/commissions-decisions/gd_supernova-pte-ltd_06102022.pdf>).

## 2. Students aged 16–17 (and NTU's under-21 rule)

Source: PDPC *Advisory Guidelines on the PDPA for Children's Personal Data in the Digital Environment*
(28 Mar 2024) —
<https://www.pdpc.gov.sg/-/media/files/pdpc/pdf-files/advisory-guidelines/advisory-guidelines-on-the-pdpa-for-children's-personal-data-in-the-digital-environment_mar24.pdf>.
They apply to online services likely to be accessed by anyone under 18.

- **§4.2** A child aged 13–17 "may give valid consent" if the policies on collection, use, disclosure and
  withdrawal are readily understandable to them, including the consequences. If there is reason to
  doubt understanding, get a parent's consent.
- **§4.3** An organisation in an education setting may choose a higher age of consent.
- **§4.4** Withdrawing consent must be as easy as giving it.
- **§4.6** Consent given as a child stays valid at 18.
- Notices must use age-appropriate, readily understandable language; infographics or short video are
  suggested.
- Children's personal data is "generally considered to be sensitive personal data" needing a higher
  standard of protection (citing *Singapore Taekwondo Federation* [2018] SGPDPC 17).
- Organisations are encouraged to run a **Data Protection Impact Assessment** before releasing a
  product likely to be used by children (Annex A has sample questions).

**NTU is stricter for research.** NTU-IRB *Research Involving Minors* —
<https://www.ntu.edu.sg/research/research-integrity-office/institutional-review-board/guidelines/research-involving-minors>:
a minor is "a person who is below 21 years of age and who has never been married"; consent is needed
from the minor **and at least one parent or guardian**. Online parental consent is allowed only for
social/behavioural/educational studies of less than minimal risk. Waivers exist but have narrow
conditions (minimal risk, cannot practicably be done otherwise, listed categories). Most NTU
undergraduates are 19–24, so **some pilot participants will be minors by NTU's definition**; either
recruit 21+ only, or plan for parental consent, or ask the IRB for a waiver.

## 3. NTU ethics approval for a student pilot

Sources: NTU-IRB pages —
students: <https://www.ntu.edu.sg/research/research-integrity-office/institutional-review-board/guidelines/students-research>;
exempt: <https://www.ntu.edu.sg/research/research-integrity-office/institutional-review-board/guidelines/exempt-review>;
timeline: <https://www.ntu.edu.sg/research/research-integrity-office/institutional-review-board/submission-timeline>;
policy: <https://www.ntu.edu.sg/research/research-integrity-office/institutional-review-board/policy-and-procedures>.

- **Needed?** Yes if the pilot is research (collecting data on how students learn or use Gecko, for an
  FYP, URECA, thesis, paper or evaluation). Students doing coursework research go to their **School
  Ethics Review Committee** if the study is Exempt or Expedited (and the School has one); otherwise
  NTU-IRB via the supervisor. Co-curricular projects need an advisor's approval then NTU-IRB.
  A purely commercial product trial with no research purpose may fall outside IRB — the *Review Not
  Required* category (<https://ntu.edu.sg/research/research-integrity-office/institutional-review-board/guidelines/rnr-category>)
  is the place to check — but recruiting NTU students through NTU almost always means asking the IRB.
- **Before applying:** student and supervisor need **CITI certification**; students handling personal
  data should also take the **PDPA course on NTULearn**. Applications go through the online Ethics
  Review Management Portal with the supervisor.
- **Category:** Exempt requires less than minimal risk and *typically anonymous or de-identified*
  participants; screen captures and voice are identifiable and may capture third parties, so expect
  **Expedited** review. Full Board is for higher risk.
- **How long?** NTU states only intake cut-offs: Exempt and Expedited by **Monday 8 am weekly**; Full
  Board by the **15th of each month**. It gives **no turnaround time**, and warns that incomplete
  submissions or the wrong category cause delays. A realistic plan (my estimate, not NTU's figure):
  1–2 weeks for CITI training and drafting the consent form and participant information sheet, then a
  few weeks of review and revisions — **allow 4–8 weeks** before the first participant. Ask the
  Research Integrity & Ethics Office or your School ERC for current turnaround.

## 4. AI providers

### Anthropic (Claude API)

- **Training:** Commercial Terms §B: "Anthropic may not train models on Customer Content from
  Services" — <https://www.anthropic.com/legal/commercial-terms>. Data is processed under Anthropic's
  Data Processing Addendum, incorporated by reference (§C). Singapore customers contract with
  Anthropic, PBC (US).
- **Retention:** API inputs/outputs deleted within 30 days, except content flagged for Usage Policy
  violations (up to 2 years), legal holds, or features you choose (e.g. Files API). Zero-data-retention
  is available by agreement —
  <https://privacy.claude.com/en/articles/7996866-how-long-do-you-store-my-organization-s-data>,
  <https://platform.claude.com/docs/en/manage-claude/api-and-data-retention>.
- **Location:** stored in the US; inference may be routed to the US, Europe, Asia or Australia by
  default; a request-level `inference_geo: "us"` pins it to the US (at extra cost) —
  <https://platform.claude.com/docs/en/manage-claude/data-residency>,
  <https://privacy.claude.com/en/articles/7996890-where-are-your-servers-located-do-you-host-your-models-on-eu-servers>.
- **Minors:** Anthropic's Usage Policy treats anyone under 18 as a minor. Products that let minors use
  the API must disclose that users are talking to an AI, add safety measures suited to the use case
  (age checks, moderation, monitoring, education), use Anthropic's child-safety system prompt where
  provided, and comply with child-privacy laws — publicly stating compliance —
  <https://support.claude.com/en/articles/9307344-responsible-use-of-anthropic-s-models-guidelines-for-organizations-serving-minors>.
  Customers must also tell users not to rely on outputs without checking (Commercial Terms §D.3).

### DeepSeek (first-party API)

- **Location and law:** the privacy policy says DeepSeek collects, processes and stores personal data
  in the **People's Republic of China** —
  <https://cdn.deepseek.com/policies/en-US/deepseek-privacy-policy.html>. Open Platform terms are
  governed by PRC law, disputes in Hangzhou courts (§10) —
  <https://cdn.deepseek.com/policies/en-US/deepseek-open-platform-terms-of-service.html>.
- **Training:** the privacy policy lists training as a purpose, with an opt-out right; the Open
  Platform terms are **silent** on whether API inputs are used for training, and there is no documented
  API opt-out or zero-retention option. Treat API data as possibly used for training.
- **Retention:** "as long as you have an account"; no fixed period published.
- **Developer duties (Open Platform §3.3, §5.5, §8.1):** the developer is the controller for its end
  users, must tell them its processing rules, get their consent (or other legal basis) including for
  passing data to DeepSeek, handle their access/erasure requests, and label outputs as AI-generated.
- **Minors:** terms say under-18s should read them with a guardian; no other minor-specific terms.
- **PDPA view:** there is no published DeepSeek contract that promises PDPA-comparable protection, and
  the destination's law gives the state broad access to data. That leaves only the *consent to
  transfer* route, and the written summary Gecko must give would have to say plainly that protection
  is **not** comparable. For school students' screens and voices that is a weak position.
- **Mitigation:** DeepSeek's open weights are offered by other hosts (e.g. Azure, Google Cloud,
  DigitalOcean) under those hosts' terms, often with no training and selectable regions. Switching host
  keeps the model and removes the China transfer. (Secondary sources only; check the host's terms.)

### Speech provider

Not yet chosen (SPEC §9). Voice is biometric-adjacent and identifies the speaker; apply the same
checks: training, retention, location, a DPA.

## 5. What the in-app consent and disclaimer must say

Shown before first capture, in plain language a 16-year-old understands (short text plus an optional
diagram), with a real "I agree" step and a separate toggle for voice:

1. **What is collected:** screenshots of the area you choose / your screen, your voice when the mic is
   on, and what you type to Gecko. Your screen may show other people's names or messages — close them.
2. **Why:** only to tutor you (read your work, answer, give hints). Not sold, no ads.
3. **Who receives it:** each AI provider by name, its country, and the plain-language summary required
   by s26: e.g. "Anthropic (USA): does not train on your data, deletes it within 30 days, except
   flagged content kept up to 2 years." "DeepSeek (China): stored in China under Chinese law, may be
   used to train their models, no fixed deletion date" — if DeepSeek's own API is used at all.
4. **What stays on your computer:** the knowledge record, and how to view or delete it.
5. **Retention:** Gecko does not keep captures/audio after the answer (if true), and how long providers
   do.
6. **Your choices:** turn off voice, pause capture, withdraw consent at any time as easily as you gave
   it, and what stops working if you do.
7. **AI disclaimer:** you are talking to an AI, not a person; it can be wrong; check important
   answers. (Required by both Anthropic §D.3 / minors guidelines and DeepSeek §8.1.)
8. **Contact:** a named person/email who answers data-protection questions (s11).
9. **Age:** confirm 16+; in an NTU study, the separate signed ICF and parental consent for under-21s
   (that is IRB paperwork, not the in-app screen).

## 6. Recommendations

- Use **Anthropic (or another no-training, contractually bound provider) for anything carrying screens
  or voice**; keep DeepSeek first-party API to development with non-personal test data, or move to a
  non-China host of DeepSeek's weights.
- Capture the **smallest region needed**; never send the full screen by default; show a visible
  indicator while capturing.
- Do a short **DPIA** before the pilot (PDPC Annex A questions) — it also feeds the IRB application.
- For the NTU pilot: find a supervisor, get CITI done, decide **21+ only vs parental consent**, then
  apply (likely Expedited). Start at least 6–8 weeks before the planned pilot date.
- Recheck these provider terms before launch; they change often.
