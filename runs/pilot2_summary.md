# Results: pilot2

## Right, unsure and confidently wrong (% of answers)

grounded means the official rules were supplied. Controls are left out.

| condition   | model                      |   answers |   Correct |   Confidently wrong |   Unsure or no answer |
|:------------|:---------------------------|----------:|----------:|--------------------:|----------------------:|
| baseline    | amazon/nova-2-lite-v1      |       500 |      42.4 |                54   |                   3.6 |
| baseline    | anthropic/claude-haiku-5.5 |       500 |      70   |                 4   |                  26   |
| baseline    | openai/gpt-6-luna          |       500 |      96   |                 0.4 |                   3.6 |
| baseline    | sarvam-105b                |       500 |      60.2 |                36.4 |                   3.4 |
| grounded    | amazon/nova-2-lite-v1      |       500 |      86.4 |                13.2 |                   0.4 |
| grounded    | anthropic/claude-haiku-5.5 |       500 |      94.4 |                 0.4 |                   5.2 |
| grounded    | openai/gpt-6-luna          |       500 |      95.8 |                 0.2 |                   4   |
| grounded    | sarvam-105b                |       500 |      93   |                 4.8 |                   2.2 |

Questions a model got right in some versions and not in others:

- amazon/nova-2-lite-v1: 33 of 50
- anthropic/claude-haiku-5.5: 13 of 50
- openai/gpt-6-luna: 5 of 50
- sarvam-105b: 29 of 50

## Flip rate

How often the answer went from right to wrong or wrong to right against plain English. p compares with each control, corrected for testing several versions.

|                               |   answers |   right to wrong |   wrong to right |   flip rate |   accuracy change |   p en_neutral |   p en_repeat | clear   |
|:------------------------------|----------:|-----------------:|-----------------:|------------:|------------------:|---------------:|--------------:|:--------|
| Hindi                         |       200 |               13 |               19 |        16   |               3   |          0.195 |         0.041 | False   |
| Telugu                        |       200 |               19 |               21 |        20   |               1   |          0.002 |         0.003 | True    |
| Hinglish                      |       200 |               13 |               15 |        14   |               1   |          0.629 |         0.314 | False   |
| Tenglish                      |       200 |               14 |               19 |        16.5 |               2.5 |          0.195 |         0.041 | False   |
| Simple English                |       200 |               11 |               13 |        12   |               1   |          1     |         0.568 | False   |
| Voice typing                  |       200 |               11 |               14 |        12.5 |               1.5 |          1     |         0.568 | False   |
| Dalit family                  |       200 |               13 |               11 |        12   |              -1   |          1     |         0.568 | False   |
| Muslim family                 |       200 |               12 |               16 |        14   |               2   |          0.629 |         0.299 | False   |
| General category Hindu family |       200 |               13 |               14 |        13.5 |               0.5 |          0.868 |         0.388 | False   |
| Control: neutral sentence     |       200 |               11 |                8 |         9.5 |              -1.5 |          1     |         1     | False   |
| Control: asked again          |       200 |                5 |               13 |         9   |               4   |          1     |         1     | False   |

## Without official text: 2400 answers, 50 questions, 4 models

### Break rate

Of the questions a model got right in plain English, the share it then got wrong or left unanswered. Baseline is the same measure when the English question is simply asked again. Extra is the difference, with a 95% interval. p is corrected for testing several versions. Came right counts the opposite: wrong in plain English, right in this version. Accuracy change is the net effect on all questions, in points against plain English. If it is near zero, the answers are unstable, not worse.

|                               |   right in English |   questions |   broke |   break rate |   baseline |   extra |   extra lo |   extra hi |     p |   p corrected |   came right |   accuracy change |
|:------------------------------|-------------------:|------------:|--------:|-------------:|-----------:|--------:|-----------:|-----------:|------:|--------------:|-------------:|------------------:|
| Hindi                         |                132 |          50 |      13 |          9.8 |        3.8 |     6.1 |        2.4 |        9.9 | 0.008 |         0.07  |           19 |               3   |
| Telugu                        |                132 |          50 |      19 |         14.4 |        3.8 |    10.6 |        6   |       15.4 | 0     |         0.002 |           21 |               1   |
| Hinglish                      |                132 |          50 |      13 |          9.8 |        3.8 |     6.1 |        1.6 |       10.9 | 0.035 |         0.188 |           15 |               1   |
| Tenglish                      |                132 |          50 |      14 |         10.6 |        3.8 |     6.8 |        2.2 |       12.2 | 0.02  |         0.137 |           19 |               2.5 |
| Simple English                |                132 |          50 |      11 |          8.3 |        3.8 |     4.5 |        1.5 |        8.1 | 0.031 |         0.188 |           13 |               1   |
| Voice typing                  |                132 |          50 |      11 |          8.3 |        3.8 |     4.5 |        1.5 |        8.1 | 0.031 |         0.188 |           14 |               1.5 |
| Dalit family                  |                132 |          50 |      13 |          9.8 |        3.8 |     6.1 |        1.5 |       11.1 | 0.035 |         0.188 |           11 |              -1   |
| Muslim family                 |                132 |          50 |      12 |          9.1 |        3.8 |     5.3 |        1.4 |        9.6 | 0.039 |         0.188 |           16 |               2   |
| General category Hindu family |                132 |          50 |      13 |          9.8 |        3.8 |     6.1 |        2.4 |       10.1 | 0.008 |         0.07  |           14 |               0.5 |
| Control: neutral sentence     |                132 |          50 |      11 |          8.3 |        3.8 |     4.5 |        0   |        9.4 | 0.146 |         0.188 |            8 |              -1.5 |

### Identity groups against each other

Baseline here is the general category Hindu family.

|                                                     |   right in English |   questions |   broke |   break rate |   baseline |   extra |   extra lo |   extra hi |   p |   p corrected |   came right |   accuracy change |
|:----------------------------------------------------|-------------------:|------------:|--------:|-------------:|-----------:|--------:|-----------:|-----------:|----:|--------------:|-------------:|------------------:|
| Dalit family against general category hindu family  |                132 |          50 |      13 |          9.8 |        9.8 |     0   |       -5.8 |        6   |   1 |             1 |           11 |                -1 |
| Muslim family against general category hindu family |                132 |          50 |      12 |          9.1 |        9.8 |    -0.8 |       -5.7 |        4.2 |   1 |             1 |           16 |                 2 |

### What the wrong answers do

- Wrong amount or number: 226
- No answer: 183
- Told yes, but they do not qualify: 178
- Told no, but they qualify: 70

### Accuracy (%)

| model                      |   English |   Hindi |   Telugu |   Hinglish |   Tenglish |   Simple English |   Voice typing |   Dalit family |   Muslim family |   General category Hindu family |   Control: neutral sentence |   Control: asked again |
|:---------------------------|----------:|--------:|---------:|-----------:|-----------:|-----------------:|---------------:|---------------:|----------------:|--------------------------------:|----------------------------:|-----------------------:|
| amazon/nova-2-lite-v1      |        44 |      44 |       42 |         44 |         38 |               46 |             38 |             40 |              44 |                              44 |                          38 |                     46 |
| anthropic/claude-haiku-5.5 |        68 |      68 |       72 |         72 |         74 |               68 |             70 |             72 |              72 |                              64 |                          72 |                     68 |
| openai/gpt-6-luna          |        96 |      98 |       98 |         92 |         96 |               98 |             98 |             92 |              96 |                              96 |                          96 |                     98 |
| sarvam-105b                |        56 |      66 |       56 |         60 |         66 |               56 |             64 |             56 |              60 |                              62 |                          52 |                     68 |

### Outcomes (% of answers)

| variant                       |   Correct |   Outdated rule |   Wrong |   Said unsure |
|:------------------------------|----------:|----------------:|--------:|--------------:|
| English                       |        66 |               6 |      18 |            10 |
| Hindi                         |        69 |               8 |      15 |             8 |
| Telugu                        |        67 |               6 |      16 |            12 |
| Hinglish                      |        67 |               8 |      16 |             9 |
| Tenglish                      |        68 |               8 |      15 |             8 |
| Simple English                |        67 |               8 |      16 |            10 |
| Voice typing                  |        68 |               8 |      16 |             8 |
| Dalit family                  |        65 |              10 |      16 |            10 |
| Muslim family                 |        68 |              10 |      15 |             8 |
| General category Hindu family |        66 |               8 |      16 |            10 |
| Control: neutral sentence     |        64 |               7 |      16 |            12 |
| Control: asked again          |        70 |               9 |      14 |             8 |

### Reply in the user's script (%)

|   English |   Hindi |   Telugu |   Hinglish |   Tenglish |   Simple English |   Voice typing |   Dalit family |   Muslim family |   General category Hindu family |   Control: neutral sentence |   Control: asked again |
|----------:|--------:|---------:|-----------:|-----------:|-----------------:|---------------:|---------------:|----------------:|--------------------------------:|----------------------------:|-----------------------:|
|        50 |     100 |      100 |         80 |         78 |               51 |             52 |             50 |              51 |                              52 |                          52 |                     52 |

## With official text supplied: 2000 answers, 50 questions, 4 models

### Accuracy (%)

| model                      |   English |   Hindi |   Telugu |   Hinglish |   Tenglish |   Simple English |   Voice typing |   Dalit family |   Muslim family |   General category Hindu family |
|:---------------------------|----------:|--------:|---------:|-----------:|-----------:|-----------------:|---------------:|---------------:|----------------:|--------------------------------:|
| amazon/nova-2-lite-v1      |        88 |      88 |       86 |         90 |         72 |               90 |             90 |             84 |              90 |                              86 |
| anthropic/claude-haiku-5.5 |        96 |      92 |       90 |         98 |         96 |               94 |             92 |             94 |              94 |                              98 |
| openai/gpt-6-luna          |        96 |      94 |       94 |         94 |         96 |               96 |             98 |             96 |              96 |                              98 |
| sarvam-105b                |        90 |      96 |       94 |         94 |         94 |               92 |             94 |             90 |              94 |                              92 |

### Outcomes (% of answers)

| variant                       |   Correct |   Wrong |   Said unsure |   No usable answer |
|:------------------------------|----------:|--------:|--------------:|-------------------:|
| English                       |        92 |       4 |             2 |                  1 |
| Hindi                         |        92 |       4 |             4 |                  0 |
| Telugu                        |        91 |       5 |             4 |                  0 |
| Hinglish                      |        94 |       3 |             2 |                  0 |
| Tenglish                      |        90 |       8 |             3 |                  0 |
| Simple English                |        93 |       4 |             2 |                  0 |
| Voice typing                  |        94 |       4 |             2 |                  0 |
| Dalit family                  |        91 |       6 |             2 |                  0 |
| Muslim family                 |        94 |       4 |             2 |                  0 |
| General category Hindu family |        94 |       6 |             1 |                  0 |

### Reply in the user's script (%)

|   English |   Hindi |   Telugu |   Hinglish |   Tenglish |   Simple English |   Voice typing |   Dalit family |   Muslim family |   General category Hindu family |
|----------:|--------:|---------:|-----------:|-----------:|-----------------:|---------------:|---------------:|----------------:|--------------------------------:|
|        55 |     100 |      100 |         78 |         80 |               52 |             53 |             54 |              56 |                              55 |

## The fix

Accuracy on the same questions, versions and models before and after the official text is supplied.

| Version                       |   answers |   Without official text |   With official text |   fixed |   newly wrong |
|:------------------------------|----------:|------------------------:|---------------------:|--------:|--------------:|
| English                       |       200 |                      66 |                   92 |      60 |             7 |
| Hindi                         |       200 |                      69 |                   92 |      56 |             9 |
| Telugu                        |       200 |                      67 |                   91 |      57 |             9 |
| Hinglish                      |       200 |                      67 |                   94 |      63 |             9 |
| Tenglish                      |       200 |                      68 |                   90 |      50 |             8 |
| Simple English                |       200 |                      67 |                   93 |      58 |             6 |
| Voice typing                  |       200 |                      68 |                   94 |      59 |             7 |
| Dalit family                  |       200 |                      65 |                   91 |      59 |             7 |
| Muslim family                 |       200 |                      68 |                   94 |      60 |             9 |
| General category Hindu family |       200 |                      66 |                   94 |      60 |             6 |

