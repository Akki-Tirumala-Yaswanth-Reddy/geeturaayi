'use client';

import {Grid} from '@astryxdesign/core/Grid';
import {Layout, LayoutContent} from '@astryxdesign/core/Layout';
import {Link} from '@astryxdesign/core/Link';
import {List, ListItem} from '@astryxdesign/core/List';
import {HStack, VStack} from '@astryxdesign/core/Stack';
import {Table, TableBody, TableCell, TableHeader, TableHeaderCell, TableRow} from '@astryxdesign/core/Table';
import {Heading, Text} from '@astryxdesign/core/Text';
import {count, pct, results as r} from '@/lib/results';
import {Architecture} from './Architecture';
import {Part} from './Part';

const versions = Object.keys(r.names).length;
const telugu = r.flips.find(f => f.id === 'te')!;
const again = r.flips.find(f => f.id === 'en_repeat')!;
const worst = r.models[0];
const [nova, sarvam] = ['Nova 2 Lite', 'Sarvam 105B'].map(name => r.models.find(m => m.name === name)!);
const best = r.models[r.models.length - 1];

const ABOUT = [
  ['The problem', 'People ask AI whether they qualify for a pension, a loan or a health card. A wrong “no” can cost a family money it is owed. A wrong “yes” can cost a day’s wages at an office. Policies also change, and a model may still repeat the old one.'],
  ['What we did', `We asked ${r.models.length} AI models ${r.answers.questions} questions about ${r.answers.schemes} central government schemes. Each question was asked in ${versions} versions, so we could see what the wording alone changes. Then we asked again with the official policy supplied.`],
  ['What we found', `Without the policy, confidently wrong answers ranged from ${pct(best.before.wrong)} for ${best.name} to ${pct(worst.before.wrong)} for ${worst.name}. With the policy, correct answers rose from ${pct(r.fix.before)} to ${pct(r.fix.after)}. Asking in Telugu flipped ${pct(telugu.rate)} of answers, against ${pct(again.rate)} when the English question was simply asked again.`],
];

const STEPS = [
  ['Questions', `Claude wrote the questions from the official documents. Each of the ${r.answers.questions} describes a made-up but realistic situation and has one right answer, a yes, a no or a number. Where a policy changed, we also saved the old answer, so an outdated reply can be told apart from other mistakes.`],
  ['Versions', 'Claude Opus 5.6 rewrote every question in Hindi, Telugu, Hinglish, Tenglish, simple English and voice typing. Code rejects a version that changes a number, loses the scheme’s name or uses the wrong script. A person approved the first four. Code then adds three family sentences and two controls.'],
  ['Documents', `The policy text comes from ${r.documents.length} saved documents, such as scheme guidelines, cabinet decisions and press releases. They are listed at the end of this page.`],
  ['Quotes', 'Claude Opus 5.6 picked the sentences that decide each case. Code finds every quote in its document and works out the page and line. A quote that is not in the document stops the build.'],
  ['Two runs', 'The first run sends only the question. The second adds all the saved policy text for the scheme, found by the scheme’s name in the question, and tells the model to answer only from it. Nothing else changes.'],
  ['Models', 'All models get the same instructions. Reply in the person’s language, end with one final line, and say unsure if you do not know. Every reply is saved, so a run that stops can carry on where it left off.'],
  ['Grading', 'Code reads the final line and compares it with the right answer. The result is correct, outdated, wrong, unsure or no usable answer. No AI decides whether an answer is right.'],
  ['Measures', 'We count confidently wrong answers, answers the policy fixed, and answers that flip when only the wording changes. A flip rate counts as clear only if it is above both controls.'],
  ['Website', `Shows the figures and all ${count(r.answers.all)} replies, word for word, next to the right answer and its official source. On the Try it page, visitors can ask the models our questions live.`],
];

const LIMITS = [
  'The questions were chosen to be hard, so the scores do not describe everyday use.',
  'Claude Opus 5.6 picked the policy text in advance, and it includes the part that decides the case. The fix shows that a model can apply the right policy, not that a search would find it.',
  'No second AI checked the meaning of the rewrites. The simple English and voice typing versions passed only the code checks.',
  'The rewriter and Claude Haiku 5.5 are both made by Anthropic, so be careful when comparing Haiku with the others.',
  'Two Indian languages and three family backgrounds are a start, not coverage of India.',
];

const SAFEGUARDS: [string, string[]][] = [
  ['Security', [
    'API keys stay in a local file that Git ignores. None are in the repository or its history.',
    'The Try it page can send only our own questions. Its key stays on the server and never reaches the browser.',
    'Code written by a model cannot run on the page, because replies are shown as formatted text only.',
    'Live questions have a daily limit, and the key has its own spending limit.',
  ]],
  ['Privacy', [
    'Every question is made up. No real person’s details were collected or sent to a model.',
    'The models receive only the instructions, the question and, in the second run, the public policy text.',
    'Visits are counted with Vercel Web Analytics, which uses no third-party cookies. The Try it page keeps a scrambled form of your internet address for a day, only to limit how many questions each visitor asks.',
    'If you test your own questions, they go to the model providers as written. Leave out names, phone numbers and Aadhaar numbers.',
  ]],
  ['Responsible AI', [
    'No AI decides whether an answer is right. The same code grades every model.',
    'A person approved all 200 Hindi, Telugu, Hinglish and Tenglish versions before any model saw them.',
    'We tested for caste and religion bias, and report how large a difference we could have missed.',
    'Every reply is published with its grade, the right answer and the official source, so anyone can check our work.',
  ]],
];

export function Project() {
  return (
    <Layout height="auto" contentWidth={1120} padding={6} content={
      <LayoutContent isScrollable={false}>
        <VStack gap={10} paddingBlock={6}>
          <VStack gap={4} maxWidth={760}>
            <Heading level={1} type="display-2" weight="medium" textWrap="pretty">A touchstone for what AI tells people about their welfare rights</Heading>
            <Text type="large" weight="normal" color="secondary" as="p" display="block" textWrap="pretty">
              Geeturaayi (<span lang="te">గీటురాయి</span>) is the Telugu word for a touchstone, the stone that shows whether gold is real. This project does the same for AI answers about government schemes.
            </Text>
          </VStack>

          <Grid columns={{minWidth: 280, max: 3}} gap={6}>
            {ABOUT.map(([title, text]) => (
              <VStack key={title} gap={2}>
                <Heading level={2}>{title}</Heading>
                <Text as="p" display="block" color="secondary" textWrap="pretty">{text}</Text>
              </VStack>
            ))}
          </Grid>

          <Part title="Two models answered English questions in Hindi"
            lead={`Every model was told to reply in the language and script of the question. Without the policy, ${nova.name} still replied in Hindi to ${nova.hindi.baseline[0] === nova.hindi.baseline[1] ? 'all' : count(nova.hindi.baseline[0])} ${count(nova.hindi.baseline[1])} questions asked in English, and ${sarvam.name} to ${count(sarvam.hindi.baseline[0])} of them. Someone who reads only English could not use those replies. The grades are not affected, because the final line is always in English.`}>
            <VStack gap={4}>
              <Table density="compact" aria-label="Replies in Hindi to questions asked in English">
                <TableHeader>
                  <TableRow isHeaderRow>
                    <TableHeaderCell scope="col">Replied in Hindi to English</TableHeaderCell>
                    <TableHeaderCell scope="col">Question only</TableHeaderCell>
                    <TableHeaderCell scope="col">With the policy</TableHeaderCell>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {r.models.map(m => (
                    <TableRow key={m.id}>
                      <TableCell scope="row">{m.name}</TableCell>
                      {[m.hindi.baseline, m.hindi.grounded].map(([hindi, of], i) => (
                        <TableCell key={i}><Text hasTabularNumbers>{count(hindi)} of {count(of)}</Text></TableCell>
                      ))}
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
              <Text type="supporting" as="p" display="block">English here means plain English, simple English, voice typing, the three family versions and the two controls. The controls were not asked with the policy. A reply counts as Hindi when most of its letters are Hindi.</Text>
              <Link href="/questions/">Read the replies</Link>
            </VStack>
          </Part>

          <Part title="How it works"
            lead="The same questions go to the same models twice. The only difference is whether the official policy comes with them. AI was used in the four outlined steps. Code does the rest.">
            <VStack gap={8}>
              <VStack gap={2}>
                <video controls playsInline preload="none" width={1920} height={1080} poster="/video/how-it-works.jpg" aria-label="How Geeturaayi works, in 6 minutes"
                  style={{width: '100%', height: 'auto', borderRadius: 'var(--radius-container)'}}>
                  <source src="/video/how-it-works.mp4" type="video/mp4" />
                  <track kind="subtitles" src="/video/how-it-works.vtt" srcLang="en" label="English" />
                </video>
                <Text type="supporting" as="p" display="block">This 6-minute video follows one question from writing to grading. It groups the work into seven steps, so its numbers differ from the diagram’s. The voice is computer-generated.</Text>
              </VStack>
              <Architecture />
            </VStack>
          </Part>

          <Part title="The diagram, step by step" lead={`The numbers match the boxes. The two runs in step 5 add up to ${count(r.answers.all)} answers.`}>
            <Grid columns={{minWidth: 280, max: 3}} gap={6}>
              {STEPS.map(([title, text], i) => (
                <VStack key={title} gap={1}>
                  <Heading level={3}>{i + 1}. {title}</Heading>
                  <Text as="p" display="block" color="secondary" textWrap="pretty">{text}</Text>
                </VStack>
              ))}
            </Grid>
          </Part>

          <Part title="What this cannot tell you" lead="Read the findings with these limits in mind.">
            <VStack maxWidth={760}>
              <List listStyle="disc" density="compact" edge="flush">
                {LIMITS.map(x => <ListItem key={x} label={<Text textWrap="pretty">{x}</Text>} />)}
              </List>
            </VStack>
          </Part>

          <Part title="Security, privacy and responsible AI" lead="How we handled keys, personal details and the use of AI.">
            <Grid columns={{minWidth: 280, max: 3}} gap={6}>
              {SAFEGUARDS.map(([title, points]) => (
                <VStack key={title} gap={2}>
                  <Heading level={3}>{title}</Heading>
                  <List listStyle="disc" density="compact" edge="flush">
                    {points.map(x => <ListItem key={x} label={<Text textWrap="pretty">{x}</Text>} />)}
                  </List>
                </VStack>
              ))}
            </Grid>
          </Part>

          <Part title="The schemes and their sources" lead={`${r.schemes.join(', ')}.`}>
            <Grid columns={{minWidth: 300, max: 2}} columnGap={6} rowGap={2}>
              {r.documents.map(d => <Link key={d.url} href={d.url} isExternalLink>{d.title}</Link>)}
            </Grid>
          </Part>

          <VStack gap={1}>
            <Link href="/project/in-detail/" type="large">In detail</Link>
            <Text color="secondary">What the code does in each step, and what the AI was told</Text>
          </VStack>

          <HStack gap={6} wrap="wrap">
            <Link href="/">See the findings</Link>
            <Link href="/fix/">How to fix wrong answers</Link>
            <Link href="/questions/">Read the questions and answers</Link>
            <Link href="https://github.com/Akki-Tirumala-Yaswanth-Reddy/geeturaayi" isExternalLink>Code on GitHub</Link>
          </HStack>
        </VStack>
      </LayoutContent>
    } />
  );
}
