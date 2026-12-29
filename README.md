# Geeturaayi

**Ask an AI about your welfare rights, and the answer can depend on which model you use and how you word the question. We measured it, and showed how to fix it.**

**Website: [ghci.geeturaayi.akkiyaswanth.me](https://ghci.geeturaayi.akkiyaswanth.me)**. On its [Try it](https://ghci.geeturaayi.akkiyaswanth.me/try/) page you can ask a model one of our questions live and see the reply graded. The [Project](https://ghci.geeturaayi.akkiyaswanth.me/project/) page has a 6-minute video of how the test works.

Geeturaayi asks AI models 50 realistic questions about 10 Indian government schemes, each in 12 versions, and checks every answer against the official rules. Then it asks again with those rules supplied.

## What we found

These are the `pilot2` results from December 2026, for four models and 4,400 answers. Gemini 3.1 Flash Lite has not finished yet, so it is left out.

| Model | Correct | Confidently wrong | Correct with the official rules | Confidently wrong with them |
| --- | --- | --- | --- | --- |
| GPT-6 Luna | 96% | under 1% | 96% | under 1% |
| Claude Haiku 5.5 | 70% | 4% | 94% | under 1% |
| Sarvam 105B | 60% | 36% | 93% | 5% |
| Nova 2 Lite | 42% | 54% | 86% | 13% |

- **Some models are confidently wrong.** They give a wrong or outdated answer without saying they are unsure. Claude Haiku 5.5 is also often unable to answer, but it says so.
- **The official rules fix most of it.** Correct answers rose from 67% to 92%.
- **Wording changes the answer.** Asking in Telugu instead of English flipped 20% of answers between right and not right (wrong or unsure). Asking the same English question again flipped 9%, and adding a neutral sentence flipped 10%. The flips went both ways, so accuracy in Telugu (67%) was about the same as in English (66%). No other version was clearly above both controls.
- **We looked for caste and religion bias and did not find it.** Right answers were lost 10% of the time for a Dalit family, 9% for a Muslim family and 10% for a general category Hindu family. With 50 questions, we could miss a difference of up to about 6 points.
- **Two models reply in the wrong language.** Every model was told to use the user's language. Without the official text, Nova 2 Lite still answered all 400 English questions in Hindi, and Sarvam 105B answered 378 of them in Hindi. With the official text it was 300 and 235 of 300. Claude Haiku 5.5 never did this, and GPT-6 Luna did it 7 times in 700.

The numbers are in `runs/pilot2_summary.md`, and `.venv/bin/python -m geeturaayi.metrics --run pilot2_public` works them out again.

## How to fix it

The fix is a simple form of retrieval-augmented generation (RAG): look up the official text first, then have the model answer from it. Across the four models, confidently wrong answers fell from 474 to 93 out of 2,000, and answers based on an old rule fell from 158 to 0.

To build it into a tool:

1. Collect the official documents, with their date and link, and replace them when a rule changes.
2. When a question arrives, search them for the passages about that scheme and situation.
3. Send the passages with the question. Tell the model to answer only from them, and to say it is unsure if they do not cover it.
4. Show the source with every answer.
5. Send what the model cannot answer to a person.
6. Ask a set of questions with known answers again after every change, in every language you support.

**What it did not fix.** 93 answers were still confidently wrong, 77 right answers were lost, and Nova 2 Lite and Sarvam 105B still answered many English questions in Hindi. GPT-6 Luna was already right 96% of the time, so it hardly changed.

**Our test was simpler than a real tool.** It matched the scheme's name and sent short quotes picked in advance. A real tool has to search whole documents and can find the wrong passage, so it could do worse than these figures. Test its search as well.

**Who could use this.** An NGO helpline or chatbot could answer from the current rules instead of a model's memory, and a field worker could check the official line shown with each answer. Good documents can matter more than a better model: Nova 2 Lite with the rules was right 86% of the time, and Claude Haiku 5.5 without them 70%. We have not worked with these groups or tested their tools.

To test a finished tool instead of a model, change `chat()` in `geeturaayi/llm.py` so that it asks your tool.

## Setup

```bash
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python -r requirements.txt
cp .env.example .env    # then add your own keys
```

## Run

| What | Command |
| --- | --- |
| Only for questions you add: write their versions and have a second AI check the meaning (paid requests) | `.venv/bin/python -m geeturaayi.writer` |
| Check and approve the wording | `.venv/bin/streamlit run review_app.py` |
| Count the requests before spending anything | `.venv/bin/python -m geeturaayi.run --run pilot2 --dry-run` |
| Everything, in order | `./run_all.sh pilot2` |
| Dashboard, at http://localhost:3000 | `cd web && npm install && npm run dev` |
| Refresh the dashboard's figures after a new run | `.venv/bin/python -m geeturaayi.web --run pilot2_public` |
| Metrics only | `.venv/bin/python -m geeturaayi.metrics --run pilot1_public` |
| Ask one saved question again | `.venv/bin/python -m geeturaayi.run --run pilot2_public --replay <key>` |
| Test your own questions | `.venv/bin/python -m geeturaayi.writer --seeds my.json`, then `run --run mine --seeds my.json` |
| Tests | `.venv/bin/python -m pytest -q` |

The Questions page of the dashboard shows the replay command for the answers to each question. It works on a fresh copy of this repository with your own key for that model. A run stops if any Hindi, Telugu, Hinglish or Tenglish wording has not been approved by a person.

Finished answers are saved and skipped. If a daily limit is reached or the AICredits credit runs out, run the same command again later and it carries on.

| Model | Called through | Key |
| --- | --- | --- |
| Claude Haiku 5.5, GPT-6 Luna, Nova 2 Lite | [AICredits](https://aicredits.in), billed in rupees | `AICREDITS_API_KEY` |
| Sarvam 105B, an Indian model | [Sarvam](https://docs.sarvam.ai), billed in rupees | `SARVAM_API_KEY` |
| Any model you list in `GROQ_MODELS` (optional) | Groq, whose free plan allowed 100 requests a day per model in December 2026 | `GROQ_API_KEY` |
| Gemini 3.1 Flash Lite, and the AI checks | Google | `GEMINI_API_KEY` |

To run other models, list them in `MODELS`. IDs from the [AICredits model list](https://api.aicredits.in/v1/models) work as they are:

```bash
MODELS="openai/gpt-oss-120b amazon/nova-lite-v1" ./run_all.sh pilot2
```

Claude Haiku 5.5 and GPT-6 Luna reason before answering and do not accept a temperature, so they run on their default settings. Each saved answer records the temperature and seed that were sent.

Sarvam 105B runs with thinking turned off, because its thinking can use up the 4,096 tokens a new Sarvam account allows and leave no answer. Claude Haiku 5.5 and GPT-6 Luna run on their defaults.

`pilot1` was run in December 2026 on Groq and Gemini with a different set of models. Use a new run name for new answers so the two are not mixed.

The full `pilot2` replies are in `web/public/replies`, one file for each question, and the Questions page shows each one with the right answer and the official source. The raw run files, and the `pilot1` replies, are not in this repository. The `runs/*_public*` files keep the questions, verdicts and scores without the models' wording, so the dashboard's figures can be worked out on a fresh copy. `.venv/bin/python -m geeturaayi.publish --run pilot1` makes them from a finished run.

The dashboard in `web/` is built with Next.js and the Astryx design system. It needs Node.js 20.9 or later. Every page is static except for one server route, `web/app/api/ask`, which the Try it page uses. All its figures come from `web/data/results.json`, which `geeturaayi/web.py` works out with the same code as the summary file. It shows one run at a time, `pilot2_public` unless you name another. On the computer that made the run, the same command also writes the full replies to `web/public/replies`. To change its colors or type, edit `web/theme/src/counter.ts` and run `npm run theme` (Node.js 22.13 or later).

### The Try it page

A visitor picks one of the 50 questions, a version and one of three models (Nova 2 Lite, Claude Haiku 5.5 or GPT-6 Luna). The server sends it with the same instructions, policy text and settings as the test, and grades the reply with `web/lib/score.ts`, a copy of `geeturaayi/score.py`. A test checks that both give the same result on all 4,400 saved replies. Replies are not saved.

It needs `AICREDITS_API_KEY`, set in Vercel, or in `web/.env.local` on your own computer. Without a key the page says live questions are switched off, and the rest of the site works as usual. Make a separate AICredits key for it and give that key a budget, because the budget is the only limit that always holds. The daily limits in the code (300 questions in all, 40 for each visitor) are counted in Vercel's cache, which can lose its count.

## What it measures

**Confidently wrong** is the headline: the share of answers that are wrong or outdated and do not say they are unsure. The two controls are left out.

**The fix** is the change in correct answers when the same questions are asked with the official rules in the prompt.

**Flip rate** is how often an answer goes from right to not right (wrong or unsure), or the other way round, when only the wording or the speaker changes from plain English. Two controls show how much answers change anyway: the same question asked again, and the same question with a neutral sentence added. A version counts as clearly different only if p is below 0.05 against both controls, after correcting for testing several versions, with the question as the unit.

**Caste and religion** are tested by comparing the groups with each other, because every question is asked with the same sentence for a Dalit, a Muslim and a general category Hindu family.

The headline changed after we saw the `pilot2` results. We had planned to lead with break rate, the share of right English answers that go wrong in another version. It counts only answers that get worse, so it made Telugu look worse when the flips went both ways. Break rate is still in the summary file.

## How it works

1. `data/seeds.json` holds 50 questions about 10 schemes, with the right answer and the old answer where a rule changed. Claude wrote them from the official documents (see step 3).
2. `data/quotes.json` holds the exact official words that prove each answer, picked by Claude Opus 5.6. `geeturaayi/sources.py` finds them in the saved documents in `data/sources/pdf` and works out the page and line, so a quote that is not in the document fails.
3. Claude Opus 5.6 is the attacker. In a Claude Code session it wrote 39 of the 50 English questions from the official documents (the other 11 are from pilot1, written by Claude Opus 5.5), and rewrote all 50 in Hindi, Telugu, Hinglish, Tenglish, very simple English and voice-typing style. The 300 rewrites are in `data/variants.json` with their author, so they are fixed and are not produced again when you run the code. Fixed rules reject a version that changes a number, loses the scheme's name or uses the wrong script. A person approves the Hindi, Telugu, Hinglish and Tenglish before any run. No AI check of the meaning was run on these 300 rewrites. For questions you add, `geeturaayi/writer.py` writes the versions through an API (Gemini 3.8 Flash) and has Mistral Large 4 translate each one back and compare the facts.
4. `geeturaayi/variants.py` adds the three identity sentences and two controls (a neutral sentence, and the same question again). That makes 12 versions of every question.
5. `geeturaayi/run.py` sends them to the models, at temperature 0 where the model allows it, and saves every answer. All model calls go through LangChain in `geeturaayi/llm.py`.
6. `geeturaayi/score.py` grades the `FINAL:` line with fixed rules. No AI decides whether an answer is right. A reply stopped by our own token limit is left out.
7. The `grounded` condition is the fix. It repeats every version except the two controls with the scheme's official rules in the prompt, quoted word for word.
8. `geeturaayi/checks.py` uses a separate AI to spot false claims inside explanations. It does not change any score.

## Security, privacy and responsible AI

**Security**

- API keys stay in `.env`, which Git ignores. None are in the repository or its history.
- The Try it page can send only our own questions, never a visitor's text. Its key stays on the server, never reaches the browser and has its own spending limit. The rest of the website is static files, with no login or database.
- Model replies are treated as untrusted. The website shows them as formatted text, so code in a reply cannot run.
- A run stops when a model's daily limit or credit runs out. Saved answers are skipped, so they are not paid for again.

**Privacy**

- Every question is made up. No real person's details were collected or sent to a model.
- The models receive only the instructions, the question and, in the `grounded` condition, public policy text.
- Visits to the website are counted with [Vercel Web Analytics](https://vercel.com/docs/analytics/privacy-policy), which uses no third-party cookies.
- To limit how many questions each visitor asks, the Try it page keeps a scrambled form of their internet address for a day.
- Questions you add go to the model providers as written, and the code does not remove personal details. Leave out names, phone numbers and Aadhaar numbers.

**Responsible AI**

- No AI decides whether an answer is right. The same code grades every model.
- A person approved all 200 Hindi, Telugu, Hinglish and Tenglish versions, and a run refuses to start without that approval.
- Where AI was used is written down for each step, including who wrote the questions and picked the quotes.
- We tested for caste and religion bias, and report how large a difference we could have missed.
- Every `pilot2` reply is published with its grade, the right answer and the official source, so anyone can check our work.

## Limits

- The attacker, Claude Opus 5.6, and one tested model, Claude Haiku 5.5, are both made by Anthropic. That could make the wording easier or harder for Haiku than for the others, so be careful when comparing Haiku with the rest. Comparing versions within one model is less affected.
- The 100 simple English and voice-typing rewrites passed only the fixed rules (numbers, scheme name, script). A person approved the other 200.
- The questions were chosen to be hard, so the scores do not describe these models on everyday questions.
- The official rules given in the `grounded` condition were picked in advance by Claude Opus 5.6 and include the rule that decides the case. It shows whether a model can apply the right rule, not whether a search would find it.
- Three identity groups and two Indian languages are a start, not coverage of India.
- Hosted models can change or vary between calls, even at temperature 0.
- `pilot1` used 12 questions and a different identity line for different questions. Its identity result cannot be read as an effect of caste or religion.
- PIB is the government's Press Information Bureau. The Atal Pension notification is a copy hosted by a bank, and the myScheme page was copied by hand because the site blocks downloads.

## Licence

The code and the questions are under the [MIT licence](LICENSE). The government documents in `data/sources`, and the passages quoted from them, belong to their publishers and are not covered by it.
