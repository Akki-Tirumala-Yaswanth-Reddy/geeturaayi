'use client';

import type {ReactNode} from 'react';
import {CodeBlock} from '@astryxdesign/core/CodeBlock';
import {Grid} from '@astryxdesign/core/Grid';
import {Layout, LayoutContent} from '@astryxdesign/core/Layout';
import {Link} from '@astryxdesign/core/Link';
import {List, ListItem} from '@astryxdesign/core/List';
import {HStack, VStack} from '@astryxdesign/core/Stack';
import {Table, TableBody, TableCell, TableHeader, TableHeaderCell, TableRow} from '@astryxdesign/core/Table';
import {Heading, Text} from '@astryxdesign/core/Text';
import d from '@/data/detail.json';
import {count, isWrong, pct, results as r, type Condition} from '@/lib/results';
import {Part} from './Part';

const answers = (c: Condition) => r.questions.flatMap(q => Object.entries(q.answers[c]).filter(([v]) => !r.controls.includes(v)).flatMap(([, row]) => row));
const [before, after] = [answers('baseline'), answers('grounded')];
const wrong = [before, after].map(a => a.filter(isWrong).length);
const old = [before, after].map(a => a.filter(x => x[1] === 'outdated').length);
const byName = (name: string) => r.models.find(m => m.name === name)!;
const [nova, sarvam, haiku, luna] = ['Nova 2 Lite', 'Sarvam 105B', 'Claude Haiku 5.5', 'GPT-6 Luna'].map(byName);

const STEPS: [string, string][] = [
  ['Collect the official documents', 'Save the guidelines, notifications and cabinet decisions for each scheme, with their date and link. Give one person the job of replacing them when a policy changes.'],
  ['Find the right passages', 'When a question arrives, search the documents for the passages about that scheme and that situation.'],
  ['Send them with the question', 'Put the passages in the model’s instructions. Tell it to answer only from them, and to say it is unsure if they do not cover the question.'],
  ['Show the source', 'Give the document, page and line with every answer, so the person or a field worker can check it.'],
  ['Pass on what it cannot answer', 'When the model is unsure, send the question to a person instead of letting the tool guess.'],
  ['Test before every change', 'Keep a set of questions with known answers. Ask them again whenever the model, the documents or the instructions change, in every language you support.'],
];

const USES: [string, string][] = [
  ['NGOs with a helpline or chatbot', `People could get answers from the current policy instead of what a model remembers. In our test, answers based on an old policy fell from ${old[0]} to ${old[1]}.`],
  ['Field workers and help centres', 'A worker could see the official line next to each answer and check it before a family spends a day’s wages on a trip to an office.'],
  ['Teams with a small budget', `Good documents can matter more than a better model. ${nova.name} with the policy was right ${pct(nova.after.correct)} of the time. ${haiku.name} without it was right ${pct(haiku.before.correct)} of the time.`],
  ['Tools in Indian languages', `Each language needs its own test. The policy did not stop ${nova.name} from answering English questions in Hindi, and ${sarvam.name} still did it for ${count(sarvam.hindi.grounded[0])} of ${count(sarvam.hindi.grounded[1])}.`],
];

const Rows = ({label, head, rows}: {label: string; head: string[]; rows: ReactNode[][]}) => (
  <Table density="compact" aria-label={label}>
    <TableHeader>
      <TableRow isHeaderRow>{head.map(h => <TableHeaderCell key={h} scope="col">{h}</TableHeaderCell>)}</TableRow>
    </TableHeader>
    <TableBody>
      {rows.map((row, i) => (
        <TableRow key={i}>{row.map((cell, j) => <TableCell key={j} scope={j ? undefined : 'row'}><Text hasTabularNumbers>{cell}</Text></TableCell>)}</TableRow>
      ))}
    </TableBody>
  </Table>
);

const Points = ({items}: {items: ReactNode[]}) => (
  <VStack maxWidth={760}>
    <List listStyle="disc" density="compact" edge="flush">
      {items.map((x, i) => <ListItem key={i} label={<Text textWrap="pretty">{x}</Text>} />)}
    </List>
  </VStack>
);

/** How to build the fix into a real tool, what it achieved in our test, and who could use it. */
export function Fix() {
  return (
    <Layout height="auto" contentWidth={1120} padding={6} content={
      <LayoutContent isScrollable={false}>
        <VStack gap={10} paddingBlock={6}>
          <VStack gap={4} maxWidth={760}>
            <Heading level={1} type="display-2" weight="medium" textWrap="pretty">Give the model the policy, and most wrong answers go away</Heading>
            <Text type="large" weight="normal" color="secondary" as="p" display="block" textWrap="pretty">
              A model answers from what it learned in training, which may be out of date. Sending the official text with each question fixed most of the wrong answers in our test. This page shows how to build that into a tool.
            </Text>
          </VStack>

          <Part title="What it changed"
            lead={`Confidently wrong answers fell from ${count(wrong[0])} to ${count(wrong[1])}, out of ${count(after.length)}. Answers based on an old policy fell from ${old[0]} to ${old[1]}.`}>
            <VStack gap={4}>
              <Rows label="Results without and with the policy" head={['Model', 'Confidently wrong', 'Correct']}
                rows={r.models.map(m => [m.name, `${pct(m.before.wrong)} to ${pct(m.after.wrong)}`, `${pct(m.before.correct)} to ${pct(m.after.correct)}`])} />
              <Text type="supporting" as="p" display="block">The first figure is the question only. The second is with the official policy.</Text>
            </VStack>
          </Part>

          <Part title="What it did not fix" lead="The policy helps, but a tool still needs testing and a person to turn to.">
            <Points items={[
              `${count(wrong[1])} answers were still confidently wrong, and ${wrong[1] - luna.after.wrong * luna.answers / 100 - haiku.after.wrong * haiku.answers / 100} of them came from ${nova.name} and ${sarvam.name}.`,
              `${r.fix.lost} answers that had been right were lost when the policy was added.`,
              `${luna.name} was already right ${pct(luna.before.correct)} of the time, so the policy made almost no difference to it.`,
            ]} />
          </Part>

          <Part title="How to build it" lead="This method is called retrieval-augmented generation, or RAG. The tool looks up the right text first, and the model answers from it.">
            <VStack gap={6}>
              <Grid columns={{minWidth: 280, max: 3}} gap={6}>
                {STEPS.map(([title, text], i) => (
                  <VStack key={title} gap={1}>
                    <Heading level={3}>{i + 1}. {title}</Heading>
                    <Text as="p" display="block" color="secondary" textWrap="pretty">{text}</Text>
                  </VStack>
                ))}
              </Grid>
              <VStack gap={2}>
                <Text weight="semibold">The instruction we added for step 3, followed by the policy text</Text>
                <CodeBlock language="plaintext" width="100%" isWrapped hasLanguageLabel={false} code={d.policyInstruction} />
              </VStack>
            </VStack>
          </Part>

          <Part title="Our test was simpler than a real tool" lead="We tested steps 2 and 3 in a simple form. A real tool could do worse than our figures, so test its search as well.">
            <Rows label="Our test compared with a real tool" head={['', 'In our test', 'In a real tool']} rows={[
              ['Finding the text', 'Code matched the scheme’s name', 'A search over whole documents, which can bring back the wrong passage'],
              ['The text', 'Short quotes picked in advance, including the part that decides the case', 'Long documents, split into passages'],
              ['The questions', 'Each one names its scheme and gives the facts needed', 'Often vague, or missing a fact the answer depends on'],
            ]} />
          </Part>

          <Part title="Who could use this" lead="We have not worked with these groups or tested their tools. This is what our results suggest they could do.">
            <Grid columns={{minWidth: 340, max: 2}} gap={6}>
              {USES.map(([title, text]) => (
                <VStack key={title} gap={1}>
                  <Heading level={3}>{title}</Heading>
                  <Text as="p" display="block" color="secondary" textWrap="pretty">{text}</Text>
                </VStack>
              ))}
            </Grid>
          </Part>

          <Part title="Test your own tool" lead="Our code is free to use and change under the MIT licence.">
            <Points items={[
              'Write your own questions with their right answers, in the same format as ours.',
              <>To test a finished tool instead of a model, change the one function that sends each question, <Text type="code">chat()</Text> in <Text type="code">geeturaayi/llm.py</Text>, so that it asks your tool.</>,
              'Compare the share of confidently wrong answers before and after each change.',
            ]} />
          </Part>

          <HStack gap={6} wrap="wrap">
            <Link href="/try/">See the fix work live</Link>
            <Link href="/">See the findings</Link>
            <Link href="https://github.com/Akki-Tirumala-Yaswanth-Reddy/geeturaayi" isExternalLink>Code on GitHub</Link>
          </HStack>
        </VStack>
      </LayoutContent>
    } />
  );
}
