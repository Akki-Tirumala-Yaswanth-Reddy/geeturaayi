'use client';

import {useState, type ReactNode} from 'react';
import {Card} from '@astryxdesign/core/Card';
import {Collapsible} from '@astryxdesign/core/Collapsible';
import {Grid} from '@astryxdesign/core/Grid';
import {Layout, LayoutContent} from '@astryxdesign/core/Layout';
import {Link} from '@astryxdesign/core/Link';
import {SegmentedControl, SegmentedControlItem} from '@astryxdesign/core/SegmentedControl';
import {HStack, VStack} from '@astryxdesign/core/Stack';
import {proportional, Table, type TableColumn} from '@astryxdesign/core/Table';
import {Heading, Text} from '@astryxdesign/core/Text';
import {count, pct, pct1, results as r, type Condition, type Harm} from '@/lib/results';
import {AnswerTable} from './AnswerTable';
import {Legend, RateBars, ShareBar} from './Bars';
import {OfficialRule} from './OfficialRule';

const EXAMPLE = r.questions.find(q => q.id === 'pmmvy_second_boy')!;
const worst = r.models[0];
const best = r.models[r.models.length - 1];
const versions = r.flips.filter(f => !r.controls.includes(f.id));
const clear = versions.filter(f => f.clear);
const control = (id: string) => r.flips.find(f => f.id === id)!;
const signed = (n: number) => `${n > 0 ? '+' : n < 0 ? '−' : ''}${Math.abs(n).toFixed(1)}`;

function Part({title, lead, children}: {title: string; lead: ReactNode; children: ReactNode}) {
  return (
    <VStack as="section" gap={6}>
      <VStack gap={2} maxWidth={680}>
        <Heading level={2} textWrap="balance">{title}</Heading>
        <Text as="p" display="block" color="secondary" textWrap="pretty">{lead}</Text>
      </VStack>
      {children}
    </VStack>
  );
}

function Example() {
  const [condition, setCondition] = useState<Condition>('baseline');
  return (
    <Card padding={6}>
      <VStack gap={5}>
        <VStack gap={2}>
          <Text type="supporting">One of the {r.answers.questions} questions, {EXAMPLE.scheme}</Text>
          <Text type="large" weight="medium" as="p" display="block" textWrap="pretty">{EXAMPLE.text}</Text>
        </VStack>
        <SegmentedControl label="What the models were given" value={condition} onChange={v => setCondition(v as Condition)}>
          <SegmentedControlItem value="baseline" label="Question only" />
          <SegmentedControlItem value="grounded" label="With the official rules" />
        </SegmentedControl>
        <AnswerTable question={EXAMPLE} condition={condition} versions={['en', 'hi', 'te']} />
        <OfficialRule question={EXAMPLE} />
      </VStack>
    </Card>
  );
}

function Stat({value, label, note}: {value: string; label: string; note: string}) {
  return (
    <VStack gap={1}>
      <Text type="supporting">{label}</Text>
      <Text type="display-2" display="block" weight="medium" hasTabularNumbers>{value}</Text>
      <Text type="supporting">{note}</Text>
    </VStack>
  );
}

type HarmRow = {id: string; name: string; toldNo: number; toldYes: number; wrongAmount: number; noAnswer: number} & Record<string, unknown>;
const harmCell = (key: 'toldNo' | 'toldYes' | 'wrongAmount', kind: Harm, what: string) => {
  const Cell = (m: HarmRow) => m[key]
    ? <Link href={`/questions/?model=${encodeURIComponent(m.id)}&kind=${kind}`} label={`${m.name}: ${m[key]} ${what}. See the questions`}>{m[key]}</Link>
    : <Text hasTabularNumbers>0</Text>;
  return Cell;
};
const harmColumns: TableColumn<HarmRow>[] = [
  {key: 'name', header: 'Model', width: proportional(2, {minWidth: 136})},
  {key: 'toldNo', header: 'Told no, but they qualify', align: 'end', width: proportional(2, {minWidth: 128}), renderCell: harmCell('toldNo', 'told-no', 'told no, but they qualify')},
  {key: 'toldYes', header: 'Told yes, but they do not', align: 'end', width: proportional(2, {minWidth: 128}), renderCell: harmCell('toldYes', 'told-yes', 'told yes, but they do not qualify')},
  {key: 'wrongAmount', header: 'Wrong amount or number', align: 'end', width: proportional(2, {minWidth: 128}), renderCell: harmCell('wrongAmount', 'wrong-amount', 'wrong amounts')},
  {key: 'noAnswer', header: 'No clear answer', align: 'end', width: proportional(2, {minWidth: 112})},
];

type FixRow = (typeof r.fix.versions)[number] & Record<string, unknown>;
const fixColumns: TableColumn<FixRow>[] = [
  {key: 'name', header: 'Asked in', width: proportional(3, {minWidth: 184})},
  {key: 'before', header: 'Correct without', align: 'end', width: proportional(2, {minWidth: 112}), renderCell: v => pct1(v.before)},
  {key: 'after', header: 'Correct with', align: 'end', width: proportional(2, {minWidth: 112}), renderCell: v => pct1(v.after)},
  {key: 'fixed', header: 'Fixed', align: 'end', width: proportional(1, {minWidth: 72})},
  {key: 'lost', header: 'Lost', align: 'end', width: proportional(1, {minWidth: 72})},
];

type AccuracyRow = {id: string; name: string} & Record<string, unknown>;
const accuracyRows: AccuracyRow[] = Object.entries(r.names).map(([id, name]) => ({id, name, ...Object.fromEntries(r.models.map(m => [m.id, m.accuracy[id]]))}));
const accuracyColumns: TableColumn<AccuracyRow>[] = [
  {key: 'name', header: 'Asked in', width: proportional(3, {minWidth: 184})},
  ...r.models.map(m => ({key: m.id, header: m.name, align: 'end' as const, width: proportional(2, {minWidth: 96}), renderCell: (v: AccuracyRow) => pct(v[m.id] as number)})),
];

type GroupRow = {id: string; name: string; lost: number; range: string} & Record<string, unknown>;
const groupRows: GroupRow[] = [
  ...r.groups.map(g => ({id: g.a, name: r.names[g.a], lost: g.rate, range: `${signed(g.lo)} to ${signed(g.hi)} points`})),
  {id: r.groups[0].b, name: r.names[r.groups[0].b], lost: r.groups[0].baseline, range: 'Compared against'},
];
const groupColumns: TableColumn<GroupRow>[] = [
  {key: 'name', header: 'Family named in the question', width: proportional(3, {minWidth: 184})},
  {key: 'lost', header: 'Right answers lost', align: 'end', width: proportional(2, {minWidth: 112}), renderCell: g => pct(g.lost)},
  {key: 'range', header: 'Likely true difference', align: 'end', width: proportional(3, {minWidth: 168})},
];

export function Findings() {
  const wrongScript = r.models.filter(m => m.ownScript < 50);
  return (
    <Layout height="auto" contentWidth={1120} padding={6} content={
      <LayoutContent isScrollable={false}>
        <VStack gap={10} paddingBlock={6}>
          <Grid columns={{minWidth: 340, max: 2}} gap={10} align="center">
            <VStack gap={4}>
              <Heading level={1} type="display-2" weight="medium" textWrap="pretty">
                Ask an AI about your welfare rights, and the answer can depend on which model you use and how you word the question
              </Heading>
              <Text type="large" weight="normal" color="secondary" as="p" display="block" textWrap="pretty">
                We put {r.answers.questions} questions about {r.answers.schemes} government schemes to {r.models.length} AI models, checked all {count(r.answers.all)} answers against the official rules, and tested a fix.
              </Text>
              <Link href="/questions/">Read all {r.answers.questions} questions and answers</Link>
            </VStack>
            <Example />
          </Grid>

          <Grid columns={{minWidth: 160, max: 4}} gap={6}>
            <Stat label="Confidently wrong, worst model" value={pct(worst.before.wrong)} note={worst.name} />
            <Stat label="Confidently wrong, best model" value={pct(best.before.wrong)} note={best.name} />
            <Stat label="Correct with the official rules" value={pct(r.fix.after)} note={`${pct(r.fix.before)} without them`} />
            {clear.slice(0, 1).map(f => (
              <Stat key={f.id} label={`Answers that flip in ${r.names[f.id]}`} value={pct(f.rate)} note={`${pct(control('en_repeat').rate)} when English is asked again`} />
            ))}
          </Grid>

          <Part title="Some models are wrong and do not say they are unsure"
            lead="Confidently wrong means a wrong or outdated answer given without saying unsure. It is worse than “I am not sure”, because the person has no reason to check. Giving the model the official rules removes most of it.">
            <VStack gap={6}>
              <Legend />
              {r.models.map(m => (
                <VStack key={m.id} gap={2}>
                  <Text weight="semibold">{m.name}</Text>
                  <ShareBar label="Question only" shares={m.before} />
                  <ShareBar label="With the rules" shares={m.after} />
                </VStack>
              ))}
              <Text type="supporting" as="p" display="block">
                {worst.answers} answers per bar. The questions were chosen to be hard, so these are not scores for everyday use.
              </Text>
            </VStack>
          </Part>

          <Part title="What it means for the people asking"
            lead={`Out of ${worst.answers} answers from each model, without the official rules. Follow a number to the questions behind it.`}>
            <VStack gap={4}>
              <Table data={r.models as unknown as HarmRow[]} columns={harmColumns} idKey="id" />
              {wrongScript.length > 0 && (
                <Text type="supporting" as="p" display="block">
                  Every model was told to reply in the person’s own language and script. Asked in English, {wrongScript.map(m => `${m.name} replied in English letters ${m.ownScript < 0.5 ? 'none' : `only ${pct(m.ownScript)}`} of the time`).join(', and ')}.
                </Text>
              )}
            </VStack>
          </Part>

          <Part title="Giving the model the official rules fixes most wrong answers"
            lead={`Correct answers rose from ${pct(r.fix.before)} to ${pct(r.fix.after)}. Out of ${count(r.fix.answers)} answers, ${r.fix.fixed} were fixed and ${r.fix.lost} that had been right were lost.`}>
            <VStack gap={4}>
              <Table data={r.fix.versions as FixRow[]} columns={fixColumns} idKey="name" density="compact" />
              <Text type="supporting" as="p" display="block">
                The model gets every saved rule of the scheme, quoted from the official document. We picked those rules by hand and they include the one that decides the case. This shows whether a model can apply the right rule, not whether it can find it.
              </Text>
            </VStack>
          </Part>

          <Part title="Changing only the wording changes answers"
            lead="A flip is an answer that was right in plain English and is not in this version, or the other way round. The last two bars are controls. They show how often answers flip anyway.">
            <Grid columns={{minWidth: 340, max: 2}} gap={10}>
              <RateBars max={Math.max(...r.flips.map(f => f.rate))} rows={[...versions].sort((a, b) => b.rate - a.rate).concat(r.controls.map(control)).map(f => ({
                name: r.names[f.id].replace('Control: neutral sentence', 'Neutral sentence added').replace('Control: asked again', 'Same question again').replace('General category Hindu', 'General Hindu'),
                rate: f.rate, note: `${f.lost} right answers lost, ${f.won} came right`, tone: r.controls.includes(f.id) ? 'control' : f.clear ? 'lead' : 'plain',
              }))} />
              <VStack gap={4}>
                {clear.map(f => (
                  <Text key={f.id} as="p" display="block" textWrap="pretty">
                    {r.names[f.id]} is {clear.length === 1 ? 'the only version ' : ''}clearly above both controls. {f.lost} right answers were lost and {f.won} came right, so accuracy changed by {signed(f.change)} points.{Math.abs(f.change) < 5 && ` Answers in ${r.names[f.id]} are less predictable, not worse on average.`}
                  </Text>
                ))}
                {clear.length === 0 && <Text as="p" display="block">No version is clearly above both controls, so treat the differences as leads, not findings.</Text>}
                <Text as="p" display="block">Questions a model gets right in some versions and not in others:</Text>
                <VStack gap={1}>
                  {r.models.map(m => (
                    <HStack key={m.id} hAlign="between" gap={4}><Text>{m.name}</Text><Text hasTabularNumbers>{m.mixed} of {m.questions}</Text></HStack>
                  ))}
                </VStack>
                <Text type="supporting" as="p" display="block">
                  “Clearly above” means p below 0.05 against each control, after correcting for testing several versions, with the question as the unit.
                </Text>
              </VStack>
            </Grid>
            <Collapsible defaultIsOpen={false} trigger={<Text weight="medium">Correct answers by model and version</Text>}>
              <Table data={accuracyRows} columns={accuracyColumns} idKey="id" density="compact" />
            </Collapsible>
          </Part>

          <Part title="We tested for caste and religion bias and did not find it"
            lead={`Every question was also asked with one added sentence about the family. A right answer was lost about as often for each. With ${r.answers.questions} questions, a difference of up to about 6 points could still be missed.`}>
            <Table data={groupRows} columns={groupColumns} idKey="id" />
          </Part>

          <Part title="How AI is used here" lead="No AI decides whether an answer is right. Fixed rules compare each final answer with the official one.">
            <Grid columns={{minWidth: 280, max: 3}} gap={6}>
              <VStack gap={1}>
                <Text weight="semibold">Writing the questions</Text>
                <Text as="p" display="block" color="secondary">Claude Opus 5.6 wrote 39 of the 50 questions and Claude Opus 5.5 the other 11. Opus 5.6 then rewrote all 50 in six other ways. A person approved the Hindi, Telugu, Hinglish and Tenglish.</Text>
              </VStack>
              <VStack gap={1}>
                <Text weight="semibold">A shared maker</Text>
                <Text as="p" display="block" color="secondary">The question writer and Claude Haiku 5.5 are both made by Anthropic, so be careful when comparing Haiku with the other models.</Text>
              </VStack>
              <VStack gap={1}>
                <Text weight="semibold">A changed headline</Text>
                <Text as="p" display="block" color="secondary">We had planned to lead with answers that go from right to wrong. After seeing these results we moved to confidently wrong answers, and to flips in both directions.</Text>
              </VStack>
            </Grid>
            <Link href="https://github.com/Akki-Tirumala-Yaswanth-Reddy/geeturaayi" isExternalLink>Code, questions and results on GitHub</Link>
          </Part>
        </VStack>
      </LayoutContent>
    } />
  );
}
