'use client';

import dynamic from 'next/dynamic';
import {useRouter, useSearchParams} from 'next/navigation';
import {useMemo, useState} from 'react';
import {Button} from '@astryxdesign/core/Button';
import {CodeBlock} from '@astryxdesign/core/CodeBlock';
import {Collapsible} from '@astryxdesign/core/Collapsible';
import {EmptyState} from '@astryxdesign/core/EmptyState';
import {Layout, LayoutContent, LayoutPanel} from '@astryxdesign/core/Layout';
import {List, ListItem} from '@astryxdesign/core/List';
import {SegmentedControl, SegmentedControlItem} from '@astryxdesign/core/SegmentedControl';
import {Selector} from '@astryxdesign/core/Selector';
import {HStack, VStack} from '@astryxdesign/core/Stack';
import {Heading, Text} from '@astryxdesign/core/Text';
import {useMediaQuery} from '@astryxdesign/core/hooks';
import {HARMS, harmOf, isWrong, langOf, results as r, type Condition, type Harm, type Question} from '@/lib/results';
import {AnswerTable} from './AnswerTable';
import {OfficialRule} from './OfficialRule';

const VERSIONS = Object.keys(r.names).filter(v => !r.controls.includes(v));
const ALL = 'all';
/** Full replies can contain false advice, so only `npm run dev` shows them. A build leaves this out. */
const Replies = process.env.NODE_ENV === 'development' ? dynamic(() => import('./Replies').then(m => m.Replies)) : null;

/** Confidently wrong answers to a question without the official policy, controls left out. */
function wrongCount(q: Question, model: string) {
  return VERSIONS.reduce((n, v) => n + q.answers.baseline[v].filter((a, i) => isWrong(a) && (model === ALL || r.models[i].id === model)).length, 0);
}

export function Questions() {
  const params = useSearchParams();
  const router = useRouter();
  const isNarrow = useMediaQuery('(max-width: 899px)');
  const [condition, setCondition] = useState<Condition>('baseline');
  const [version, setVersion] = useState('en');

  const model = r.models.some(m => m.id === params.get('model')) ? params.get('model')! : ALL;
  const kind = params.get('kind') && params.get('kind')! in HARMS ? (params.get('kind') as Harm) : ALL;
  const isFiltered = model !== ALL || kind !== ALL;

  const shown = useMemo(() => r.questions
    .map(q => ({q, wrong: wrongCount(q, model)}))
    .filter(x => kind === ALL || harmOf(x.q) === kind)
    .filter(x => !isFiltered || x.wrong > 0)
    .sort((a, b) => b.wrong - a.wrong), [model, kind, isFiltered]);
  const current = (shown.find(x => x.q.id === params.get('q')) ?? shown[0])?.q;
  const outOf = VERSIONS.length * (model === ALL ? r.models.length : 1);

  function go(next: Record<string, string>) {
    const p = new URLSearchParams(params);
    for (const [k, v] of Object.entries(next)) if (v === ALL) p.delete(k); else p.set(k, v);
    router.replace(`/questions/?${p}`, {scroll: false});
  }

  const filters = (
    <VStack gap={3}>
      <Selector label="Model" value={model} onChange={(v: string) => go({model: v})} width="100%"
        options={[{value: ALL, label: 'All models'}, ...r.models.map(m => ({value: m.id, label: m.name}))]} />
      <Selector label="What goes wrong" value={kind} onChange={(v: string) => go({kind: v})} width="100%"
        options={[{value: ALL, label: 'Anything'}, ...Object.entries(HARMS).map(([value, label]) => ({value, label}))]} />
    </VStack>
  );
  const total = shown.reduce((n, x) => n + x.wrong, 0);
  const tally = <Text type="supporting">{total} confidently wrong answers to {shown.length} questions</Text>;

  const list = (
    <LayoutPanel width={360} hasDivider label="Questions" padding={4}>
      <VStack gap={4}>
        {filters}
        {tally}
        <List density="compact" edge="outset">
          {shown.map(({q, wrong}) => (
            <ListItem key={q.id} isSelected={q.id === current?.id} onClick={() => go({q: q.id})}
              label={<Text maxLines={2} hasTruncateTooltip={false}>{q.text}</Text>}
              description={<Text type="supporting" weight="normal">{q.scheme}, {wrong} of {outOf} wrong</Text>} />
          ))}
        </List>
      </VStack>
    </LayoutPanel>
  );

  return (
    <Layout height={isNarrow ? 'auto' : 'fill'} start={isNarrow ? undefined : list} content={
      <LayoutContent padding={isNarrow ? 4 : 6} isScrollable={!isNarrow}>
        <VStack gap={6} maxWidth={880}>
          {isNarrow && (
            <VStack gap={3}>
              {filters}
              {current && (
                <Selector label="Question" value={current.id} onChange={(v: string) => go({q: v})} hasSearch width="100%"
                  options={shown.map(({q, wrong}) => ({value: q.id, label: q.text, description: `${q.scheme}, ${wrong} of ${outOf} wrong`}))} />
              )}
              {tally}
            </VStack>
          )}
          {current ? (
            <Detail question={current} condition={condition} setCondition={setCondition} version={version} setVersion={setVersion} model={model} />
          ) : (
            <EmptyState title="No wrong answers of this kind" description="This model gave none. Choose another model or kind."
              actions={<Button label="Clear filters" onClick={() => go({model: ALL, kind: ALL})} />} />
          )}
        </VStack>
      </LayoutContent>
    } />
  );
}

type DetailProps = {
  question: Question; condition: Condition; setCondition: (c: Condition) => void;
  version: string; setVersion: (v: string) => void; model: string;
};

function Detail({question, condition, setCondition, version, setVersion, model}: DetailProps) {
  const index = Math.max(0, r.models.findIndex(m => m.id === model));
  const key = question.answers.baseline[version][index][2];
  return (
    <>
      <VStack gap={3}>
        <Text type="supporting">{question.scheme}</Text>
        <Heading level={1} type="display-3" weight="medium" textWrap="pretty">
          <span lang={langOf(version)}>{question.versions[version]}</span>
        </Heading>
        <Selector label="Asked in" value={version} onChange={(v: string) => setVersion(v)} width={280}
          options={VERSIONS.map(v => ({value: v, label: r.names[v]}))} />
      </VStack>
      <OfficialRule question={question} />
      <VStack gap={3}>
        <HStack hAlign="between" vAlign="center" gap={3} wrap="wrap">
          <Heading level={2}>What each model answered</Heading>
          <SegmentedControl label="What the models were given" value={condition} onChange={v => setCondition(v as Condition)}>
            <SegmentedControlItem value="baseline" label="Question only" />
            <SegmentedControlItem value="grounded" label="With the official policy" />
          </SegmentedControl>
        </HStack>
        <AnswerTable question={question} condition={condition} versions={VERSIONS} current={version} />
        {!Replies && <Text type="supporting" as="p" display="block">Only the final answer is shown. Full replies are not published, because they can contain false advice.</Text>}
      </VStack>
      {Replies && <Replies answers={question.answers[condition][version]} title={`Full replies, asked in ${r.names[version]}${condition === 'grounded' ? ' with the official policy' : ''}`} />}
      <Collapsible defaultIsOpen={false} trigger={<Text weight="medium">Ask {r.models[index].name} again yourself</Text>}>
        <CodeBlock language="bash" width="100%" isWrapped code={`python -m geeturaayi.run --run ${r.run} --replay ${key}`} />
      </Collapsible>
    </>
  );
}
