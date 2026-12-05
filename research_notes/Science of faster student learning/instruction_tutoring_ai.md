# Instruction, Feedback, Tutoring and AI Tools That Speed Up Student Learning

Notes compiled 2026-12-05. **Verification key:** [V] means the figure was checked against a search result or fetched page in this session. [P] means it comes from prior knowledge of the primary paper; the link is the paper's DOI or landing page, but the number was **not re-checked this session**. The report writer should treat [P] numbers as well-known but should confirm them before quoting exact decimals.

Rule of thumb for reading effect sizes: an SD (d or g) from a small lab study or a researcher-designed test is usually 2-3x larger than an SD from a large field RCT measured on a standardized test. Kraft (2020) benchmarks: about 0.05 SD is small, 0.05-0.20 is medium, and 0.20 or more is large for field RCTs on standardized tests. That paper is not in the source list below, so treat this framing as [P].

---

## 1. Bloom's 2 sigma problem and modern tutoring estimates

### Takeaway
Bloom (1984) reported that one-to-one tutoring plus mastery learning gave about +2 SD over conventional class teaching. Modern meta-analyses of RCTs find much smaller but still large effects: about 0.29-0.37 SD pooled, and about 0.15-0.20 SD for programs at scale. The "2 sigma" figure is best seen as an upper bound from small, short studies.

### Cited Findings
- **Bloom (1984)** "The 2 Sigma Problem," *Educational Researcher* 13(6). Students tutored one-to-one with mastery learning scored about 2 SD above conventional-class students (the average tutored student beat about 98% of the control group). Mastery learning in a group scored about 1 SD higher. The data came from small, short PhD-student studies (Anania; Burke) with 3-week units and researcher-made tests. [P] — [Bloom 1984, DOI](https://doi.org/10.3102/0013189X013006004)
- VanLehn (2011) re-reviewed the evidence and found human tutoring d = 0.79, "much lower than the 2-sigma figure." [V] — [ERIC EJ946764](https://eric.ed.gov/?id=EJ946764); [Penn ITS course summary](https://learninganalytics.upenn.edu/ryanbaker/ITS2020/topical-wk-1/its-8.html)
- **Nickow, Oreopoulos & Quan (2020 NBER WP 27476):** the pooled effect of PreK-12 tutoring RCTs was **0.37 SD**. Effects were stronger for teacher and paraprofessional tutors and for in-school programs. [V] — [NBER w27476](https://www.nber.org/papers/w27476)
- **Published/updated version** (*American Educational Research Journal*, 2023/2024): pooled ES = **0.288 SD** (SE 0.029). Effects were largest for programs that are run by teachers or paraprofessionals, in earlier grades, held **at least 3 days per week**, and **during the school day**. [V] — [AERJ 10.3102/00028312231208687](https://journals.sagepub.com/doi/10.3102/00028312231208687); [EdWorkingPaper ai20-267](https://edworkingpapers.com/ai20-267)
- **Kraft, Schueler & Falken (2024, EdWorkingPaper 24-1031), "What Impacts Should We Expect from Tutoring at Scale?"** This re-analysis covered **265 RCTs**. Pooled effects showed "stark declines" as program scale increased. Studies that better match large US programs give estimates "a third to a half" as large as the full sample. The authors' slides frame this as **0.4 SD expectations vs. 0.15-0.20 SD at scale**, which is still "quite meaningful." [V] — [EdWorkingPaper ai24-1031](https://edworkingpapers.com/sites/default/files/ai24-1031.pdf); [NSSA study page](https://nssa.stanford.edu/studies/what-impacts-should-we-expect-tutoring-scale-exploring-meta-analytic-generalizability); [Schueler slides May 2024](https://nssa.stanford.edu/sites/default/files/schueler_slides_may2024.pdf)
- Coverage of Stanford SCALE/NSSA work links the scale decline to larger programs having **higher student-to-tutor ratios and less tutoring time**. [V, secondary] — [EdWeek, Nov 2025](https://www.edweek.org/leadership/why-hasnt-tutoring-been-more-effective/2025/11)
- High-dosage tutoring benchmark: the Chicago Saga/Match math tutoring RCTs (Guryan et al., 2021/2023) used 2:1 daily in-school tutoring and found about **0.18-0.40 SD** in math. [P] — [NBER w28531](https://www.nber.org/papers/w28531)

### Inferences
- Design features that predict big tutoring effects: high dosage (3 or more sessions per week), embedded in the school day, small ratios (1:1 to 1:3), trained and consistent tutors, and a curriculum aligned with class. For an app, the analog is frequent, short, required sessions inside existing study time, not an optional add-on.
- Realistic targets for a scalable tool: about 0.1-0.2 SD on standardized measures over a term would match "tutoring at scale." Claims of 1-2 SD should be distrusted unless the test is short-term and proximal.

### Gaps
- I found no 2025-2026 meta-analysis that updates the at-scale tutoring estimate beyond Kraft et al. 2024. The exact Guryan et al. figures were not re-verified this session.

---

## 2. Mastery learning, formative assessment and feedback

### Takeaway
Feedback is among the strongest levers (about d = 0.48 on average). However, it varies a lot, and about a third of feedback interventions **make performance worse**, especially when the feedback shifts attention to the self (praise, grades, comparison) rather than the task. Mastery learning (do not advance until the current unit is mastered, with corrective loops) gives moderate-to-large effects in older meta-analyses.

### Cited Findings
- **Kluger & DeNisi (1996)**, *Psychological Bulletin* 119:254-284. Meta-analysis of **607 effect sizes, 23,663 observations**. Feedback interventions improved performance on average (**d = 0.41**), but **over one-third decreased performance**. A secondary summary puts it at about 38% negative. Feedback Intervention Theory says effectiveness falls as attention moves "up the hierarchy" from task details toward the self. [V] — [Kluger & DeNisi abstract (HUJI)](https://cris.huji.ac.il/en/publications/the-effects-of-feedback-interventions-on-performance-a-historical/); [PDF](https://mrbartonmaths.com/resourcesnew/8.%20Research/Marking%20and%20Feedback/The%20effects%20of%20feedback%20interventions.pdf)
- **Wisniewski, Zierer & Hattie (2020)** "The Power of Feedback Revisited," *Frontiers in Psychology*. **435 studies, k = 994, N > 61,000**. Medium overall effect **d = 0.48**, which is lower than earlier Visible Learning claims of 0.70-0.79. Impact depends strongly on **information content**: high-information feedback (task + process + self-regulation) works best. Effects are larger on cognitive and motor outcomes than on motivational and behavioural ones. Significant heterogeneity means feedback "cannot be understood as a single consistent form of treatment." [V] — [Frontiers full text](https://www.frontiersin.org/articles/10.3389/fpsyg.2019.03087/full); [PMC6987456](https://pmc.ncbi.nlm.nih.gov/articles/PMC6987456)
- **Hattie & Timperley (2007)** "The Power of Feedback," *Review of Educational Research* 77(1). The model has three questions (Where am I going? How am I going? Where to next?) and four levels (task, process, self-regulation, self). Feedback at the **self level (praise) is least effective**. Process and self-regulation feedback best support deep learning. [P] — [DOI 10.3102/003465430298487](https://doi.org/10.3102/003465430298487)
- **Mastery learning:** Kulik, Kulik & Bangert-Drowns (1990), *Review of Educational Research*, meta-analysis of 108 studies. Mean effect about **0.52 SD** on achievement. Effects were larger for weaker students and when mastery criteria were stricter. [P] — [DOI 10.3102/00346543060002265](https://doi.org/10.3102/00346543060002265)
- **Formative assessment:** Black & Wiliam (1998), "Assessment and Classroom Learning," reported typical effects of about 0.4-0.7 SD. Later critics (e.g., Kingston & Nash 2011) estimated a much smaller median of about 0.20 SD with better-controlled studies. [P] — [Black & Wiliam DOI](https://doi.org/10.1080/0969595980050102); [Kingston & Nash DOI](https://doi.org/10.1111/j.1745-3992.2011.00220.x)

### Inferences
- For a learning tool, feedback should be **immediate, specific to the task/step, explain the next step (process), and avoid ego-focused praise or ranking**. Feedback that just gives the answer without requiring the learner to act on it risks the "crutch" effect (see §5).
- Mastery gating (do not advance until a criterion is met, with corrective re-teaching) is well supported, but it costs time. The speed gain comes from not having to re-learn later material built on weak foundations.

### Gaps
- Exact Kulik et al. 1990 and Black & Wiliam figures were not re-verified this session.

---

## 3. Explicit/direct instruction vs. discovery/inquiry; productive failure

### Takeaway
For novices, **pure unguided discovery underperforms explicit instruction** (d about -0.38). **Guided/enhanced discovery** beats both unassisted discovery and plain explicit instruction (d about +0.30). The well-designed exception is **productive failure**: a short attempt at a hard problem *before* explicit instruction, which then consolidates. It helps conceptual understanding and transfer when implemented with fidelity. The two camps converge: *explicit instruction is required; the question is whether a short, structured struggle comes first.*

### Cited Findings
- **Kirschner, Sweller & Clark (2006)** "Why Minimal Guidance During Instruction Does Not Work," *Educational Psychologist* 41(2). Based on cognitive load theory, novices lack the schemas to benefit from discovery. Worked examples and explicit guidance are more efficient, and guidance can be faded as expertise grows (expertise reversal). [P] — [DOI 10.1207/s15326985ep4102_1](https://doi.org/10.1207/s15326985ep4102_1)
- **Alfieri, Brooks, Aldrich & Tenenbaum (2011)**, *Journal of Educational Psychology* 103(1):1-18, **164 studies**. Explicit instruction beat **unassisted discovery (d = -0.38)**. **Enhanced/assisted discovery** (guidance, scaffolding, elicited self-explanation, worked examples) beat other instruction (**d = 0.30**). Both p < .001. Caveat: many studies were small lab experiments. [V] — [Alfieri et al. 2011 PDF](https://www.fisme.science.uu.nl/publicaties/literatuur/2011_alfieri_discovery_learning.pdf); [Texas LD Center summary](https://texasldcenter.org/?p=364). One blog reports guided discovery d = 0.5 overall / 0.29 for math; this was not reconciled — [Mathematical Musings](https://mathematicalmusings.substack.com/p/yes-actually)
- **Sinha & Kapur (2021)** "When Problem Solving Followed by Instruction Works: Evidence for Productive Failure," *Review of Educational Research*. **53 studies, 166 comparisons**. Problem-solving-then-instruction (PS-I) vs. instruction-then-problem-solving: unadjusted **g = 0.36 [0.20, 0.51]**. When implemented with **high fidelity** to productive-failure principles, **g = 0.37-0.58**. After publication-bias adjustment, the estimated true effect was **g = 0.87** (this is a model-based estimate; do not mix it up with the raw figure). Benefits concentrate on **conceptual knowledge and transfer**, not procedural skill. Low-fidelity PF does no better than comparisons. [V] — [x-mol abstract](https://www.x-mol.com/paper/1406031499744456704); [OUCI record](https://ouci.dntb.gov.ua/works/4KnMgZq7); DOI 10.3102/00346543211019105
- **Direct Instruction (Engelmann-style program):** Stockard et al. (2018), *Review of Educational Research*, 328 studies over half a century. Effects were consistently positive, about 0.5-0.6 SD across subjects. [P] — [DOI 10.3102/0034654317751919](https://doi.org/10.3102/0034654317751919)

### Inferences
- Default for fast learning by novices: explicit explanation plus worked examples, then faded practice. Use short "productive failure" attempts (a few minutes of trying a novel problem with prior-knowledge hooks, followed by explicit consolidation that compares student attempts to the canonical solution) for conceptual topics where transfer matters.
- An AI tutor should not be "Socratic-only." Endless questioning without ever explaining is unassisted discovery by another name.

### Gaps
- Stockard et al. exact figures were not re-verified this session.

---

## 4. Intelligent tutoring systems (pre-LLM)

### Takeaway
Step-based ITSs (feedback and hints on each step, not just the final answer) are nearly as effective as human tutors in research studies (about 0.76 vs. 0.79 SD). Large field RCTs of commercial or school-deployed systems show smaller but real effects (about 0.1-0.2 SD on standardized tests), usually only after teachers learn to implement them.

### Cited Findings
- **VanLehn (2011)**, *Educational Psychologist* 46(4). Human tutoring **d = 0.79**. **Step-based ITS d = 0.76**. Substep-based tutoring is about the same. **Answer-based** systems (CAI) are clearly weaker (about 0.31 [P]). The belief that finer interaction granularity yields ever-larger gains "was not confirmed." [V] — [ERIC EJ946764](https://eric.ed.gov/?id=EJ946764); [arXiv 1302.7081 listing](https://bohrium.dp.tech/paper/arxiv/1302.7081)
- **Kulik & Fletcher (2016)** "Effectiveness of Intelligent Tutoring Systems: A Meta-Analytic Review," *Review of Educational Research* 86(1), 50 controlled evaluations. **Median effect about 0.66 SD**. Effects were much larger on locally developed tests than on standardized tests (standardized about 0.13 SD). [P] — [DOI 10.3102/0034654315581420](https://doi.org/10.3102/0034654315581420)
- **Carnegie Learning Cognitive Tutor Algebra I at scale (Pane, Griffin, McCaffrey & Karam, 2014, RAND; *Educational Evaluation and Policy Analysis*)**: cluster RCT across about 147 schools in 7 states, with matched pairs randomized. The WWC rated it as "meets standards without reservations." The WWC table shows about **-0.02 in year 1 and about 0.08 or higher in year 2** (scraped table garbled). From prior knowledge, the paper reports no year-1 effect and about **+0.20 SD in year 2 for high schools**, which suggests teachers needed a year to adapt. [V for design/WWC rating; P for 0.20] — [RAND EP50410](https://www.rand.org/pubs/external_publications/EP50410.html); [WWC study 82101](https://ies.ed.gov/ncee/WWC/Study/82101)
- **ASSISTments (Roschelle, Feng, Murphy & Mason, 2016, *AERA Open*)**: an SRI randomized field trial in Maine (2012-2014) with 7th-grade math homework. It gives immediate correctness feedback, hints, and teacher reports on common errors. Treated students scored **8.84 points higher** on the end-of-year test. Effects were **larger for lower-performing students** [V]. Effect size **about 0.18 SD** [P] — [WPI news](https://www.wpi.edu/news/study-shows-wpi-developed-math-homework-tool-closes-learning-gap); [IES award page](https://ies.ed.gov/use-work/awards/efficacy-study-online-mathematics-homework-support-evaluation-assistments-formative-assessment-and); [NSF PAR copy](https://par.nsf.gov//servlets/purl/10275074)

### Inferences
- The active ingredients of effective ITSs are **step-level feedback, on-demand hints, mastery-based problem selection, and teacher-facing data**. These are cheap to replicate in an LLM tool, so LLM tutors should be benchmarked against this baseline, not against "no help."

### Gaps
- Kulik & Fletcher and the Roschelle 0.18 figure were not re-verified this session.

---

## 5. Generative AI tutors and chatbots (2023-2026)

### Takeaway
The evidence now shows a clear pattern. **AI designed as a tutor** (scaffolded, step-by-step, withholds answers, grounded in expert solutions, embedded in a structured course, often with a teacher present) produces **meaningful gains**: about 0.3 SD in Nigeria, and 0.63 SD or more on proximal tests at Harvard. **Unrestricted chatbot access** used for answers **raises practice scores but harms later unaided performance** (-17% in Turkey). The best-powered school-year RCT (Khanmigo, Tennessee) finds only **small gains (0.06-0.08 SD/year)**, similar to non-AI Khan practice, because **students rarely engage with the tutor**. **Engagement and "augmentation vs. automation" use patterns** are the binding constraints, not model capability.

### Cited Findings — rigorous RCTs

**Harvard physics AI tutor — Kestin, Miller, Klales, Milbourne & Ponti (Scientific Reports, June 2025; preprint 2024)**
- Randomized **crossover** RCT, **N = 194** intro-physics students at Harvard. A custom GPT-4 tutor (prompted with pedagogical best practices, scaffolding step by step, grounded in instructor-written solutions, not giving answers outright) was compared with an **in-class active-learning lesson** (a strong control). Topics were surface tension and fluid flow over 2 weeks. [V] — [PMC12179260](https://pmc.ncbi.nlm.nih.gov/articles/PMC12179260/); [Harvard Gazette](https://news.harvard.edu/gazette/story/2024/09/professor-tailored-ai-tutor-to-physics-course-engagement-doubled/)
- Learning gains were **more than double** those of the active-learning class, and students spent **less time** (median about 49 vs. 60 min). Students reported more engagement and motivation. [V, via coverage] — [KQED MindShift](https://www.kqed.org/mindshift/64694/an-ai-tutor-helped-harvard-students-learn-more-physics-in-less-time); [Hechinger Report](https://hechingerreport.org/proof-points-ai-tutor-harvard-physics/)
- Regression effect size **0.63 SD**, which is an underestimate due to ceiling. Quantile-regression estimates are higher. A secondary review says 0.73-1.3 SD; this is unverified. [V] — [PMC12179260](https://pmc.ncbi.nlm.nih.gov/articles/PMC12179260/); [ETC Journal review (secondary)](https://etcjournal.com/2025/11/10/review-of-kestin-et-al-s-june-2025-harvard-study-on-ai-tutoring/)
- **Limitations:** a single elite institution, two topics, immediate post-tests only (no retention or transfer), and outcomes measured by short researcher-designed tests.

**Turkey high-school math — Bastani, Bastani, Sungu, Ge, Kabakcı & Mariman, "Generative AI without guardrails can harm learning" (PNAS 122, 2025; SSRN 2024)**
- Field RCT with **about 1,000 high school students** across 4 practice sessions. Arms: **GPT Base** (a ChatGPT-like GPT-4 interface), **GPT Tutor** (prompts with teacher-designed hints that guard against giving answers, plus solutions provided to the model), and control. [V] — [SSRN 4895486](https://papers.ssrn.com/abstract=4895486); [PNAS via RePEc](https://ideas.repec.org/a/nas/journl/v122y2025pe2422633122.html); [Wharton Knowledge](https://knowledge.wharton.upenn.edu/article/without-guardrails-generative-ai-can-harm-education/)
- **During practice:** GPT Base +48%, GPT Tutor **+127%** vs. control. **On the unassisted exam:** GPT Base **-17%** vs. control. GPT Tutor showed **no significant difference** from control (the guardrails removed the harm but produced no net gain). [V] — same sources
- **Mechanism:** chat logs show most GPT Base users **asked for the answer**, so the AI became a "crutch." GPT Tutor students **overestimated** their learning: they felt they did better than they did. [V] — [PsyPost summary](https://www.psypost.org/unrestricted-generative-ai-harms-high-school-math-learning-by-acting-as-a-crutch/); [Wharton](https://knowledge.wharton.upenn.edu/article/without-guardrails-generative-ai-can-harm-education/)

**Nigeria (Edo State) — De Simone et al., World Bank "From Chalkboards to Chatbots" (Policy Research WP 11125, 2025)**
- RCT of a **6-week after-school program** (June-July 2024) in **9 public secondary schools**. First-year senior secondary students worked **in pairs** with Microsoft Copilot (GPT-4) on English, **with teacher facilitation** and structured prompts aligned to the curriculum. [V] — [World Bank Open Knowledge](https://openknowledge.worldbank.org/entities/publication/15e1ff08-15ae-4f7a-b2a8-d146e6c113ee/full); [RePEc wbrwps 11125](https://econpapers.repec.org/RePEc:wbk:wbrwps:11125)
- Effect **about 0.3 SD** on a composite (English, AI knowledge, digital skills), equal to **about 1.5-2 years of business-as-usual learning**. It outperformed about **80%** of developing-country education RCTs in a comparison database. **Dose-response:** each extra day attended gave larger gains, with no fade over the program. **Girls**, who started behind, gained more. There were **spillovers** to end-of-year curricular exams. [V] — [World Bank blog](https://blogs.worldbank.org/en/education/From-chalkboards-to-chatbots-Transforming-learning-in-Nigeria); [Let's Talk Development blog](https://blogs.worldbank.org/en/developmenttalk/addressing-the-learning-crisis-with-generative-ai--lessons-from-)
- Caveats: a short program, the composite includes AI and digital skills that the control group did not practice, and the sample size was not found in fetched sources. An IZA DP (Do et al.) reports **0.31 SD** on a similar composite, but the country was not confirmed. [V] — [IZA DP 19025](https://docs.iza.org/dp19025.pdf)

**Khanmigo, Tennessee — Oreopoulos & Low, "One Click Away: AI Tutoring with Khanmigo in a Two-Year School Experiment" (NBER WP 35620, Aug 2026; also EdWorkingPaper ai26-1551)**
- **Two-year cluster RCT, 18 middle schools** (Hamilton County, TN). Khanmigo was configured to coach, not give answers, and used during existing daily remedial math periods. Control students used other digital math programs plus small-group teacher instruction. [V] — [NBER w35620](https://www.nber.org/papers/w35620); [EdWorkingPaper ai26-1551](https://edworkingpapers.com/sites/default/files/ai26-1551.pdf)
- Effect: **+1.3 national percentile ranks per term, about 0.06-0.08 SD per school year**. The implied effect of a full year of *active* use is **about 0.14 SD**. This is **similar to Khan Academy practice without AI**. [V] — [NBER w35620](https://www.nber.org/papers/w35620)
- **Engagement was the bottleneck:** 96% tried it, but the median student messaged it on only about one-third of practice days and in only **17% of exercise sessions with a mistake**. Most messages were bare answers or clicks on suggested prompts. [V] — [NBER w35620](https://www.nber.org/papers/w35620); [Chalkbeat, Aug 2026](https://www.chalkbeat.org/2026/08/25/ai-tutoring-students-khanmigo-khan-academy-engagement-study/); [KQED MindShift](https://www.kqed.org/mindshift/66662/students-didnt-get-answers-from-khanmigo-they-didnt-want-its-questions-either)
- Khan Academy's own response: Khanmigo is now integrated in-line rather than in a separate tab. Company A/B tests (Oct 2025 - Apr 2026) found that giving the model structured learner-record data raised next-item correctness by about 2.7-3.4%. These are **vendor-run** results, to appear at AIED. [V] — [Khan Academy blog](https://blog.khanacademy.org/?p=21314)

**Tutor CoPilot (human-AI) — Wang, Ribeiro, Robinson, Loeb & Demszky (arXiv 2410.03017, 2024; pre-registered RCT)**
- An LLM gives *human* tutors real-time suggestions for responding pedagogically (e.g., asking guiding questions instead of giving answers). The tutors were from FEV Tutor, working with Title I students in math. J-PAL reports **783 tutors / 1,013 students**; the arXiv v1 says 900 / 1,800 (versions differ). [V] — [arXiv 2410.03017](https://arxiv.org/abs/2410.03017); [J-PAL evaluation](https://www.povertyactionlab.org/evaluation/human-ai-cooperation-improve-tutoring-united-states)
- Students were **+4 percentage points** more likely to master topics (ITT). There was a **+9 pp** gain for students of **lower-rated tutors**. Cost was about **$20 per tutor per year**. [V] — same sources

**Augmentation vs. automation — Contractor & Reyes, "Experimental Evidence on the Learning Impact of Generative AI" (arXiv 2607.08849, v2 Oct 2026; working paper)**
- Proctored in-person RCT with undergraduates writing an essay on an unfamiliar topic with vs. without GenAI, then **unaided tests immediately and 1 week later**. AI access **raised test scores**, and the gain shrank but persisted at 1 week. Gains **persisted when students used AI as a tutor ("augmentation")** and **faded when AI wrote for them ("automation")**. Students shifted time toward reading and searching, and reported more enjoyment. Sample size and SDs were not in the abstract. [V] — [arXiv 2607.08849](https://arxiv.org/abs/2607.08849)

### Cited Findings — meta-analyses (lower quality; use with caution)
- **Deng et al. (2025, *Computers & Education*)**, ChatGPT experiments: g = **0.573** on achievement. The largest effects were for self-regulated learning (g = 1.115) and case-based learning (0.836). Game-based learning was not significant. [V] — [search summary of Deng et al.](https://learninglab.uni-due.de/sites/default/files/1-s2.0-S0360131526001405-main.pdf)
- **Wang & Fan (2025)**: 51 papers from Nov 2022 to Feb 2025 found a "large positive" impact on performance. **GenAI in online learning** meta-analysis: g = **0.357** [0.148, 0.566], high heterogeneity. Another GenAI meta-analysis (21 studies) found g = 0.572, **larger for small samples and self-developed tests** than for standardized tests. [V] — [IRRODL meta-analysis](https://www.irrodl.org/index.php/irrodl/article/view/8775); [Research Square preprint](https://assets-eu.researchsquare.com/files/rs-7577394/v1/15335396298c3f818f0fbef8.html); [Sage J. Ed. Computing Research](https://journals.sagepub.com/doi/10.1177/07356331251349620)
- A **critical analysis** argues that the Deng et al. and Wang & Fan meta-analyses only partly separate controlled from confounded comparisons, so their headline effects are likely inflated. [V] — [arXiv 2509.22725](https://arxiv.org/pdf/2509.22725v2)

### Design features that separate "helps" from "crutch" (synthesised across the studies above)
- **Withhold final answers; scaffold step by step** (Bastani GPT Tutor; Kestin; Khanmigo). This is necessary to avoid harm, but *not sufficient* for gains on its own: Bastani's GPT Tutor only reached zero net effect.
- **Ground the model in expert/teacher solutions** to cut errors (Kestin; Bastani GPT Tutor). GPT-4 alone made arithmetic errors in about 8% of Bastani's problems [P].
- **Structure + embedding:** a required course sequence and set time, often with a teacher present (Nigeria, Kestin). Optional "one click away" access leads to low use (Khanmigo).
- **Force learner production:** the learner should do the retrieval or the step, then get feedback. Augmentation, not automation (Contractor & Reyes).
- **Guard against the fluency illusion:** students with AI help overestimate their learning (Bastani). Build in **unassisted checks** (closed-book quizzes, delayed retrieval) so both learner and system see true mastery.
- **Proactive, not reactive:** students rarely ask for help after mistakes (17% in Khanmigo). The tutor should step in at error points instead of waiting to be asked.
- **Augmenting human tutors** (Tutor CoPilot) is a cheap, well-evidenced path, and its gains concentrate where human tutor quality is weakest.

### Inferences
- Expected effect for a well-designed, high-engagement AI tutor: about 0.2-0.3 SD on broad measures over weeks (like Nigeria, or like tutoring at scale). Up to about 0.6 SD or more on proximal unit tests is possible (Kestin). Expect about 0.06-0.14 SD per year if engagement is optional and low (Khanmigo).
- The biggest risk is not wrong answers but **outsourced thinking**. Measure success on **unaided, delayed** performance, never on assisted practice scores (which can rise while learning falls).

### Gaps
- No large RCT yet tests **long-term retention or transfer** (months later) of LLM tutoring.
- Nigeria sample size and full SD breakdown were not retrieved. VoxDev was blocked (403).
- The Kestin quantile-regression effect size was not confirmed from the paper text.
- I did not find rigorous 2026 RCTs of newer reasoning models (o-series, Claude, Gemini 2.x+) as tutors. Most RCT evidence uses GPT-4-class models.

---

## 6. Peer instruction, learning by teaching and active learning in STEM

### Takeaway
Active learning beats traditional lecture in STEM by about 0.47 SD on exams, and cuts failure rates from about 34% to about 22%. Peer instruction (vote, discuss with a neighbour, re-vote) and "learning by teaching" (explaining to someone else) are well-supported active ingredients. The protégé effect works mainly through *actually explaining/retrieving*, not merely expecting to teach.

### Cited Findings
- **Freeman et al. (2014)** "Active learning increases student performance in science, engineering, and mathematics," *PNAS* 111(23), a meta-analysis of 225 studies. Exam scores rose by about **0.47 SD**. Failure rates were **21.8% (active) vs. 33.8% (lecture)**: lecture students were **about 1.5x as likely to fail** (risk ratio). The odds ratio of 1.95 is a different metric. [V] — [PMC4060683](https://pmc.ncbi.nlm.nih.gov/articles/PMC4060683); [UW News](https://washington.edu/news/?p=32070)
- **Peer instruction:** Crouch & Mazur (2001), "Peer Instruction: Ten years of experience and results," *American Journal of Physics* 69. Normalized gains on the Force Concept Inventory roughly doubled vs. traditional instruction at Harvard. [P] — [DOI 10.1119/1.1374249](https://doi.org/10.1119/1.1374249). Smith et al. (2009, *Science*) showed that peer discussion improves understanding even when no one in the group initially knew the answer. [P] — [DOI 10.1126/science.1165919](https://doi.org/10.1126/science.1165919)
- **Learning by teaching / protégé effect:** Nestojko et al. (2014, *Memory & Cognition*) found that expecting to teach improved recall and organisation vs. expecting a test. [P] — [DOI 10.3758/s13421-014-0416-z](https://doi.org/10.3758/s13421-014-0416-z). Koh, Lee & Lim (2018, *Applied Cognitive Psychology*) found that the benefit comes from **actually teaching without notes (which forces retrieval)**; preparing to teach alone gave little. [P] — [DOI 10.1002/acp.3410](https://doi.org/10.1002/acp.3410). Fiorella & Mayer (2013, 2014) found that teaching on video boosted delayed test performance vs. re-study. [P] — [DOI 10.1016/j.cedpsych.2013.06.001](https://doi.org/10.1016/j.cedpsych.2013.06.001)
- **Teachable agents** (e.g., Betty's Brain; Chase et al. 2009) found that students work harder for a computer "protégé" than for themselves. [P] — [DOI 10.1007/s10956-009-9180-4](https://doi.org/10.1007/s10956-009-9180-4)

### Inferences
- In an app, "explain it back to Gecko" or "teach the AI student" modes should require **retrieval-based explaining** (no notes) and should check the explanation for errors. This matches the Koh et al. mechanism and is a natural use of LLMs.
- Peer-instruction structure (commit to an answer, explain reasoning, confront a disagreeing view, re-commit) can be simulated by an AI "peer" that defends a plausible misconception.

### Gaps
- Exact Crouch & Mazur gain figures and the protégé-effect sizes were not re-verified this session. I found no RCTs of LLM-based "teach the AI" protégé designs in this search budget.
