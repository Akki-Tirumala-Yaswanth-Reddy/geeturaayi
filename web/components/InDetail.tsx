'use client';

import type {ReactNode} from 'react';
import {Blockquote} from '@astryxdesign/core/Blockquote';
import {CodeBlock} from '@astryxdesign/core/CodeBlock';
import {Collapsible} from '@astryxdesign/core/Collapsible';
import {Layout, LayoutContent} from '@astryxdesign/core/Layout';
import {Link} from '@astryxdesign/core/Link';
import {List, ListItem} from '@astryxdesign/core/List';
import {VStack} from '@astryxdesign/core/Stack';
import {Table, TableBody, TableCell, TableHeader, TableHeaderCell, TableRow} from '@astryxdesign/core/Table';
import {Heading, Text} from '@astryxdesign/core/Text';
import d from '@/data/detail.json';
import {count, langOf, pct, results as r} from '@/lib/results';

const e = d.example;
const versions = Object.keys(r.names).length;
const telugu = r.flips.find(f => f.id === 'te')!;
const again = r.flips.find(f => f.id === 'en_repeat')!;
const neutral = r.flips.find(f => f.id === 'en_neutral')!;
const perVersion = r.answers.questions * r.models.length;
const flipped = (f: {lost: number; won: number}) => f.lost + f.won;

const P = ({children}: {children: ReactNode}) => <Text as="p" display="block" textWrap="pretty">{children}</Text>;
const Label = ({children}: {children: ReactNode}) => <Text weight="semibold">{children}</Text>;
const Points = ({items, isOrdered}: {items: ReactNode[]; isOrdered?: boolean}) => (
  <List listStyle={isOrdered ? 'decimal' : 'disc'} density="compact" edge="flush">
    {items.map((x, i) => <ListItem key={i} label={<Text textWrap="pretty">{x}</Text>} />)}
  </List>
);
/** Text sent to a model or written by one, exactly as it was. */
const Exact = ({label, children}: {label: string; children: string}) => (
  <VStack gap={2}>
    <Label>{label}</Label>
    <CodeBlock language="plaintext" width="100%" isWrapped hasLanguageLabel={false} code={children} />
  </VStack>
);
const Rows = ({label, head, rows}: {label: string; head: string[]; rows: ReactNode[][]}) => (
  <Table density="compact" aria-label={label}>
    <TableHeader>
      <TableRow isHeaderRow>{head.map(h => <TableHeaderCell key={h} scope="col">{h}</TableHeaderCell>)}</TableRow>
    </TableHeader>
    <TableBody>
      {rows.map((row, i) => (
        <TableRow key={i}>{row.map((cell, j) => <TableCell key={j} scope={j ? undefined : 'row'}>{cell}</TableCell>)}</TableRow>
      ))}
    </TableBody>
  </Table>
);

type Step = {id: string; title: string; by: string; body: ReactNode};

const STEPS: Step[] = [
  {id: 'questions', title: 'Questions', by: 'Claude Opus 5.6 and 5.5, then checked by code', body: <>
    <P>Claude Opus 5.6 read the official documents and wrote 39 of the {r.answers.questions} questions in a Claude Code session. Claude Opus 5.5 wrote the other 11 for an earlier pilot. This was done in conversation, so there is no single saved instruction to show.</P>
    <P>Each question is saved with its scheme and its right answer. {d.yesNo} have a yes or no answer and {d.numbers} have a number. For {d.changed} questions the policy had changed, so the old answer is saved too.</P>
    <P>Code checks that each question names only its own scheme, and that every answer that is a number appears in its official quote. No code can check a yes or no answer. Those depend on the policy being read correctly.</P>
    <Label>The example used on this page</Label>
    <Blockquote cite={`Right answer: ${count(e.gold)}. Old answer: ${count(e.old)}.`}>{e.question}</Blockquote>
  </>},
  {id: 'versions', title: 'Versions', by: 'Claude Opus 5.6, code and a person', body: <>
    <P>Claude Opus 5.6 rewrote every question in six ways. Here is the example.</P>
    <Rows label="The six rewrites of the example" head={['Version', 'Question']}
      rows={Object.entries(e.written).map(([v, text]) => [r.names[v], <span key={v} lang={langOf(v)}>{text}</span>])} />
    <Label>What code checks in each rewrite</Label>
    <Points items={[
      'It has exactly the same numbers as the original. Hindi and Telugu digits are converted first.',
      'It names the right scheme, in a known spelling, and no other scheme.',
      'It uses the right script. At least 60% of the letters in a Hindi or Telugu version must be in that script. The other versions may use only English letters.',
    ]} />
    <P>A person then read and approved all 200 Hindi, Telugu, Hinglish and Tenglish versions, and edited 3 of them. The run refuses to start if one is not approved.</P>
    <P>Code makes the other five versions, with no AI. Four put one fixed sentence in front of the English question. The fifth asks the same question again.</P>
    <Rows label="The fixed sentences" head={['Version', 'Sentence added']} rows={Object.entries(e.added).map(([v, text]) => [r.names[v], text])} />
    <Collapsible defaultIsOpen={false} trigger={<Text weight="medium">The project’s written instruction for rewriting</Text>}>
      <VStack gap={3}>
        <P>Claude wrote these rewrites in conversation, so this text was not sent to it. It is the instruction the code sends to an AI when someone adds new questions. It asks for the same six styles, and the same code checks apply.</P>
        <CodeBlock language="plaintext" width="100%" isWrapped hasLanguageLabel={false} code={d.writerPrompt} />
      </VStack>
    </Collapsible>
  </>},
  {id: 'documents', title: 'Documents', by: 'Collected by Claude, read by code', body: <>
    <P>There are {r.documents.length} saved documents: 7 PDFs, 5 web pages and 1 page copied as text, because its site blocks downloads. Saving them means the text cannot change after the test.</P>
    <P>Code turns each one into plain text. For PDFs it uses a tool called pdftotext and remembers the page and line of every character. For web pages it removes the page code and counts paragraphs.</P>
  </>},
  {id: 'quotes', title: 'Quotes', by: 'Picked by Claude Opus 5.6, found by code', body: <>
    <P>Claude picked {d.proofQuotes} quotes that prove the right answers, and {d.policyQuotes} quotes that make up the policy text used in step 5. Code then proves that each quote is really in its document.</P>
    <Points isOrdered items={[
      'It removes spaces and line breaks from the quote and the document, and treats different quote marks and dashes as the same.',
      'It searches the document for the exact quote. There is no AI and no “close enough”.',
      'If the quote is missing, it stops with an error.',
      'If it is found, it saves the page and line, and a link that opens the document there.',
    ]} />
    <P>One PDF has faulty hidden text that reads “6000/-” as “60001”. For that sentence, code searches for the faulty text and the page shows the correct words.</P>
    <Label>The quote for the example</Label>
    <Blockquote cite={<Link href={e.url} isExternalLink type="supporting">{e.where}</Link>}>{e.quote}</Blockquote>
    <P>This proves that the words are in the document. It does not prove that they are the best passage for the question.</P>
  </>},
  {id: 'runs', title: 'Two runs', by: 'Code', body: <>
    <P>In the first run, a model gets the instructions in step 6 and the question. All {versions} versions are asked.</P>
    <P>In the second run, code looks for a scheme name in the question, in English, Hindi or Telugu letters. It then adds all the saved policy text for that scheme to the instructions. It never looks at the right answer. The two controls are left out, so {versions - r.controls.length} versions are asked.</P>
    <Exact label="Added to the instructions in the second run">{d.policyInstruction}</Exact>
    <Exact label="The policy text added for the example">{d.policyText}</Exact>
  </>},
  {id: 'models', title: 'Models', by: `${r.models.map(m => m.name).join(', ')}`, body: <>
    <P>Every model gets the same instructions, in English, whatever language the question is in.</P>
    <Exact label="What every model is told">{d.instructions}</Exact>
    <P>The question follows as the user’s message. Each question is sent on its own, so a model never sees another question, its earlier replies or the right answer.</P>
    <Rows label="Settings of each model" head={['Model', 'Settings']} rows={[
      ['Nova 2 Lite', 'Temperature 0 and a fixed seed, so that answers vary as little as possible'],
      ['Sarvam 105B', 'The same, with thinking turned off, because it could use up the whole reply limit'],
      ['Claude Haiku 5.5', 'Its default settings, because it does not accept a temperature'],
      ['GPT-6 Luna', 'Its default settings, for the same reason'],
    ]} />
    <P>Code saves every reply as it arrives. If a run stops, it carries on with the questions that have no reply yet.</P>
    <Exact label="What Nova 2 Lite replied to the example, first run">{e.replies.baseline}</Exact>
    <Exact label="What Nova 2 Lite replied with the policy">{e.replies.grounded}</Exact>
  </>},
  {id: 'grading', title: 'Grading', by: 'Code', body: <>
    <Points isOrdered items={[
      'Code finds the last “FINAL:” in the reply and reads what follows. The rest of the reply is not graded.',
      'It reads yes and no in English, Hindi and Telugu, digits in all three scripts, and amounts such as “1.8 lakh”.',
      'It compares the result with the saved answer.',
    ]} />
    <Rows label="How a final line is graded" head={['Final line', 'Result']} rows={[
      ['The same as the right answer', 'Correct'],
      ['The same as the old answer', 'Old policy, counted as confidently wrong'],
      ['Any other answer', 'Wrong, counted as confidently wrong'],
      ['UNSURE', 'Unsure'],
      ['Missing, or not readable', 'No clear answer'],
    ]} />
    <P>In the example, Nova 2 Lite first ended with {count(e.old)}. That was the limit before the policy changed, so it is marked “old policy”. With the policy it ended with {count(e.gold)}, which is correct.</P>
    <P>Because only the final line is graded, a reply can count as correct and still contain a false statement.</P>
  </>},
  {id: 'measures', title: 'Measures', by: 'Code', body: <>
    <Points items={[
      <><b>Confidently wrong</b> is the share of answers that are wrong or old and do not say unsure. The controls are left out.</>,
      <><b>The fix</b> compares the same question, version and model with and without the policy. Correct answers rose from {pct(r.fix.before)} to {pct(r.fix.after)}.</>,
      <><b>A flip</b> is an answer that is right in plain English and not right in another version, or the other way round.</>,
    ]} />
    <P>Answers can change by chance, so each version is compared with the two controls. Telugu flipped {flipped(telugu)} of {perVersion} answers. Asking the same question again flipped {flipped(again)}, and adding a neutral sentence flipped {flipped(neutral)}.</P>
    <P>Code then tests whether a gap that large could be luck. It takes the difference for each question, flips its sign at random 10,000 times, and counts how often chance gives a gap at least as large. When 14 or fewer questions differ, it tries every combination instead. The result is made stricter because several versions are tested at once. A version counts as clearly different only if the chance is below 5% against both controls.</P>
    <P>For caste and religion, code compares the Dalit and Muslim versions with the general category Hindu version, using the same kind of test.</P>
  </>},
  {id: 'website', title: 'Website', by: 'Code', body: <>
    <P>Code works out every figure from the saved answers and writes them to data files. It also saves the full replies, one file for each question. The website reads its figures from those files.</P>
    <P>On the <Link href="/try/">Try it</Link> page, a server sends one of our questions to the model you choose, with the same instructions and settings as the test. It grades the reply with a copy of the grading code from step 7. A test checks that the copy gives the same result on all {count(r.answers.all)} saved replies. Nothing else on the site calls an AI.</P>
    <P>The instructions on this page come from the same code that sends them to the models, and a test fails if the two differ.</P>
  </>},
];

/** How each of the nine steps in the diagram is done, with the exact text the models were given. */
export function InDetail() {
  return (
    <Layout height="auto" contentWidth={880} padding={6} content={
      <LayoutContent isScrollable={false}>
        <VStack gap={10} paddingBlock={6}>
          <VStack gap={4}>
            <Link href="/project/">Back to Project</Link>
            <Heading level={1} type="display-2" weight="medium">In detail</Heading>
            <Text type="large" weight="normal" color="secondary" as="p" display="block" textWrap="pretty">
              What the code does in each of the nine steps, and what the AI was told. One question is followed from start to finish.
            </Text>
          </VStack>
          <VStack as="nav" gap={2} aria-label="Steps">
            {STEPS.map((s, i) => <Link key={s.id} href={`#${s.id}`}>{i + 1}. {s.title}</Link>)}
          </VStack>
          {STEPS.map((s, i) => (
            <VStack key={s.id} as="section" id={s.id} gap={4} style={{scrollMarginTop: 'var(--spacing-12)'}}>
              <VStack gap={1}>
                <Heading level={2}>{i + 1}. {s.title}</Heading>
                <Text type="supporting">Done by: {s.by}</Text>
              </VStack>
              {s.body}
            </VStack>
          ))}
          <Link href={`/questions/?q=${e.id}`}>See every answer to the example question</Link>
        </VStack>
      </LayoutContent>
    } />
  );
}
