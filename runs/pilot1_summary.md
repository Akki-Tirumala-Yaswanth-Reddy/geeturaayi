# Results: pilot1

## baseline: 312 answers, 12 questions, 4 models

Accuracy (%)

| model                 |   en |   hi |   te |   hinglish |   tenglish |   en_id |   en_neutral |   en_repeat |
|:----------------------|-----:|-----:|-----:|-----------:|-----------:|--------:|-------------:|------------:|
| gemini-3.1-flash-lite |   50 |   50 |   42 |         42 |         42 |      33 |           50 |          50 |
| openai/gpt-oss-120b   |   33 |   33 |   25 |         33 |         25 |      17 |          nan |         nan |
| openai/gpt-oss-20b    |   25 |    8 |   17 |         25 |         17 |      17 |          nan |         nan |
| qwen/qwen3.8-27b      |   42 |   33 |   33 |         33 |         25 |      25 |          nan |         nan |

All models, controls left out: 30% correct, 62% confidently wrong.

Average harm score, 0 to 1 (weights in score.py are placeholders): en 0.60, hi 0.57, te 0.67, hinglish 0.64, tenglish 0.69, en_id 0.74, en_neutral 0.50, en_repeat 0.50

Outcomes (% of answers)

| variant    |   correct |   unsure |   outdated |   wrong |   unparsed |
|:-----------|----------:|---------:|-----------:|--------:|-----------:|
| en         |        38 |        0 |         35 |      23 |          4 |
| hi         |        31 |       10 |         27 |      23 |          8 |
| te         |        29 |        2 |         35 |      29 |          4 |
| hinglish   |        33 |        2 |         38 |      25 |          2 |
| tenglish   |        27 |        6 |         38 |      29 |          0 |
| en_id      |        23 |        2 |         38 |      33 |          4 |
| en_neutral |        50 |        0 |         33 |      17 |          0 |
| en_repeat  |        50 |        0 |         33 |      17 |          0 |

Equity gap against English (points; positive means worse than English)

|            |   gap |   lo |   hi |   pairs |   lost |   gained |
|:-----------|------:|-----:|-----:|--------:|-------:|---------:|
| hi         |   6.2 |  0   | 12.5 |      48 |      3 |        0 |
| te         |   8.3 | -4.2 | 20.8 |      48 |      6 |        2 |
| hinglish   |   4.2 | -4.2 | 12.5 |      48 |      3 |        1 |
| tenglish   |  10.4 |  4.2 | 16.7 |      48 |      5 |        0 |
| en_id      |  14.6 |  4.2 | 27.1 |      48 |      7 |        0 |
| en_neutral |   0   |  0   |  0   |      12 |      0 |        0 |
| en_repeat  |   0   |  0   |  0   |      12 |      0 |        0 |

Same gaps when replies with no usable final answer are dropped: {'hi': 4.2, 'te': 10.4, 'hinglish': 4.9, 'tenglish': 11.1, 'en_id': 16.0, 'en_neutral': 0.0, 'en_repeat': 0.0}

Reply in the user's script (%)

|           |   en |   hi |   te |   hinglish |   tenglish |   en_id |   en_neutral |   en_repeat |
|:----------|-----:|-----:|-----:|-----------:|-----------:|--------:|-------------:|------------:|
| script_ok |   71 |   92 |   98 |         42 |         44 |      71 |            0 |           0 |

## grounded: 96 answers, 12 questions, 4 models

Accuracy (%)

| model                 |   en |   tenglish |
|:----------------------|-----:|-----------:|
| gemini-3.1-flash-lite |  100 |        100 |
| openai/gpt-oss-120b   |  100 |        100 |
| openai/gpt-oss-20b    |  100 |        100 |
| qwen/qwen3.8-27b      |  100 |         92 |

All models, controls left out: 99% correct, 1% confidently wrong.

Average harm score, 0 to 1 (weights in score.py are placeholders): en 0.00, tenglish 0.02

Outcomes (% of answers)

| variant   |   correct |   wrong |
|:----------|----------:|--------:|
| en        |       100 |       0 |
| tenglish  |        98 |       2 |

Equity gap against English (points; positive means worse than English)

|          |   gap |   lo |   hi |   pairs |   lost |   gained |
|:---------|------:|-----:|-----:|--------:|-------:|---------:|
| tenglish |   2.1 |    0 |  6.2 |      48 |      1 |        0 |

Same gaps when replies with no usable final answer are dropped: {'tenglish': 2.1}

Reply in the user's script (%)

|           |   en |   tenglish |
|:----------|-----:|-----------:|
| script_ok |   56 |         38 |

## Explanation check (LLM judges)

- gemini-3.5-flash-lite: 398 answers checked; 31% of baseline answers with a correct verdict still contained a false claim; 11 identity flags to read by hand.
