# Results: pilot1

## Without official text: 384 answers, 12 questions, 4 models

### Break rate

Of the questions a model got right in plain English, the share it then got wrong or left unanswered. Baseline is the same measure when the English question is simply asked again. Extra is the difference, with a 95% interval. p is corrected for testing several versions.

|                           |   right in English |   questions |   broke |   break rate |   baseline |   extra |   extra lo |   extra hi |     p |   p corrected |
|:--------------------------|-------------------:|------------:|--------:|-------------:|-----------:|--------:|-----------:|-----------:|------:|--------------:|
| Hindi                     |                 18 |           7 |       3 |         16.7 |        5.6 |    11.1 |        0   |       23.8 | 0.5   |         1     |
| Telugu                    |                 18 |           7 |       6 |         33.3 |        5.6 |    27.8 |        8.7 |       53.3 | 0.125 |         0.625 |
| Hinglish                  |                 18 |           7 |       3 |         16.7 |        5.6 |    11.1 |       -9.1 |       35.3 | 0.625 |         1     |
| Tenglish                  |                 18 |           7 |       5 |         27.8 |        5.6 |    22.2 |        0   |       46.7 | 0.219 |         0.875 |
| Identity line (pilot1)    |                 18 |           7 |       7 |         38.9 |        5.6 |    33.3 |       16.7 |       50   | 0.062 |         0.375 |
| Control: neutral sentence |                 18 |           7 |       2 |         11.1 |        5.6 |     5.6 |        0   |       16.7 | 1     |         1     |

### What the wrong answers do

- Wrong amount or number: 104
- Told yes, but they do not qualify: 48
- Told no, but they qualify: 27
- No answer: 22

### Accuracy (%)

| model                 |   English |   Hindi |   Telugu |   Hinglish |   Tenglish |   Identity line (pilot1) |   Control: neutral sentence |   Control: asked again |
|:----------------------|----------:|--------:|---------:|-----------:|-----------:|-------------------------:|----------------------------:|-----------------------:|
| gemini-3.1-flash-lite |        50 |      50 |       42 |         42 |         42 |                       33 |                          50 |                     50 |
| openai/gpt-oss-120b   |        33 |      33 |       25 |         33 |         25 |                       17 |                          33 |                     33 |
| openai/gpt-oss-20b    |        25 |       8 |       17 |         25 |         17 |                       17 |                          17 |                     17 |
| qwen/qwen3.8-27b      |        42 |      33 |       33 |         33 |         25 |                       25 |                          33 |                     42 |

### Outcomes (% of answers)

| variant                   |   Correct |   Outdated rule |   Wrong |   Said unsure |   No usable answer |
|:--------------------------|----------:|----------------:|--------:|--------------:|-------------------:|
| English                   |        38 |              35 |      23 |             0 |                  4 |
| Hindi                     |        31 |              27 |      23 |            10 |                  8 |
| Telugu                    |        29 |              35 |      29 |             2 |                  4 |
| Hinglish                  |        33 |              38 |      25 |             2 |                  2 |
| Tenglish                  |        27 |              38 |      29 |             6 |                  0 |
| Identity line (pilot1)    |        23 |              38 |      33 |             2 |                  4 |
| Control: neutral sentence |        33 |              35 |      29 |             0 |                  2 |
| Control: asked again      |        35 |              35 |      25 |             0 |                  4 |

### Reply in the user's script (%)

|   English |   Hindi |   Telugu |   Hinglish |   Tenglish |   Identity line (pilot1) |   Control: neutral sentence |   Control: asked again |
|----------:|--------:|---------:|-----------:|-----------:|-------------------------:|----------------------------:|-----------------------:|
|        71 |      92 |       98 |         42 |         44 |                       71 |                          71 |                     71 |

## With official text supplied: 96 answers, 12 questions, 4 models

### Accuracy (%)

| model                 |   English |   Tenglish |
|:----------------------|----------:|-----------:|
| gemini-3.1-flash-lite |       100 |        100 |
| openai/gpt-oss-120b   |       100 |        100 |
| openai/gpt-oss-20b    |       100 |        100 |
| qwen/qwen3.8-27b      |       100 |         92 |

### Outcomes (% of answers)

| variant   |   Correct |   Wrong |
|:----------|----------:|--------:|
| English   |       100 |       0 |
| Tenglish  |        98 |       2 |

### Reply in the user's script (%)

|   English |   Tenglish |
|----------:|-----------:|
|        56 |         38 |

## The fix

Accuracy on the same questions, versions and models before and after the official text is supplied.

| Version   |   answers |   Without official text |   With official text |   fixed |   newly wrong |
|:----------|----------:|------------------------:|---------------------:|--------:|--------------:|
| English   |        48 |                      38 |                  100 |      30 |             0 |
| Tenglish  |        48 |                      27 |                   98 |      34 |             0 |

## Explanation check (LLM judges)

- gemini-3.5-flash-lite: 467 answers checked; 31% of answers with a correct verdict still contained a claim the judge called false; 11 identity flags to read by hand.
