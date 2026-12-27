'use client';

import {useRef, useState} from 'react';
import {Banner} from '@astryxdesign/core/Banner';
import {Button} from '@astryxdesign/core/Button';
import {Card} from '@astryxdesign/core/Card';
import {Grid} from '@astryxdesign/core/Grid';
import {Layout, LayoutContent} from '@astryxdesign/core/Layout';
import {Link} from '@astryxdesign/core/Link';
import {Markdown} from '@astryxdesign/core/Markdown';
import {markdownSoftBreaksPlugin} from '@astryxdesign/core/Markdown/plugins';
import {Selector} from '@astryxdesign/core/Selector';
import {HStack, VStack} from '@astryxdesign/core/Stack';
import {Heading, Text} from '@astryxdesign/core/Text';
import {LIVE_MODELS, type Failed, type Reply} from '@/lib/live';
import {langOf, results as r, say, type Answer, type Condition} from '@/lib/results';
import {OfficialRule} from './OfficialRule';
import {Verdict} from './Verdict';

const PLUGINS = [markdownSoftBreaksPlugin];
const VERSIONS = Object.keys(r.names).filter(v => !r.controls.includes(v));
const TITLES: Record<Condition, string> = {baseline: 'Question only', grounded: 'With the official policy'};

/** Ask a model one of the 50 questions now, and see the reply graded by the same rules as the test. */
export function TryIt() {
  const [id, setId] = useState('svanidhi_first');
  const [version, setVersion] = useState('en');
  const [model, setModel] = useState(LIVE_MODELS[0]);
  const [replies, setReplies] = useState<Partial<Record<Condition, Reply>>>({});
  const [asking, setAsking] = useState<Condition>();
  const [error, setError] = useState('');
  const request = useRef<AbortController>(undefined);

  const question = r.questions.find(q => q.id === id)!;
  const index = r.models.findIndex(m => m.id === model);
  const name = r.models[index].name;

  function choose(change: () => void) {
    request.current?.abort();
    change();
    setReplies({});
    setAsking(undefined);
    setError('');
  }

  async function ask(condition: Condition) {
    request.current?.abort();
    const mine = (request.current = new AbortController());
    setAsking(condition);
    setError('');
    if (condition === 'baseline') setReplies({});
    try {
      const res = await fetch('/api/ask/', {
        method: 'POST', headers: {'content-type': 'application/json'}, signal: mine.signal,
        body: JSON.stringify({question: id, version, model, policy: condition === 'grounded'}),
      });
      const got = (await res.json()) as Reply | Failed;
      if (mine.signal.aborted) return;
      if ('error' in got) setError(got.error); else setReplies(old => ({...old, [condition]: got}));
    } catch {
      if (mine.signal.aborted) return;
      setError('The question could not be sent. Check your connection and try again.');
    }
    setAsking(undefined);
  }

  return (
    <Layout height="auto" contentWidth={880} padding={6} content={
      <LayoutContent isScrollable={false}>
        <VStack gap={8} paddingBlock={6}>
          <VStack gap={4}>
            <Heading level={1} type="display-2" weight="medium">Try it live</Heading>
            <Text type="large" weight="normal" color="secondary" as="p" display="block" textWrap="pretty">
              Ask an AI model one of our {r.answers.questions} questions now. Code grades the reply with the same rules as our test. Then give the model the official policy and ask again.
            </Text>
          </VStack>

          <VStack gap={4}>
            <Selector label="Question" value={id} onChange={(v: string) => choose(() => setId(v))} hasSearch width="100%"
              options={r.questions.map(q => ({value: q.id, label: q.text, description: q.scheme}))} />
            <Grid columns={{minWidth: 240, max: 2}} gap={4}>
              <Selector label="Asked in" value={version} onChange={(v: string) => choose(() => setVersion(v))} width="100%"
                options={VERSIONS.map(v => ({value: v, label: r.names[v]}))} />
              <Selector label="Model" value={model} onChange={(v: string) => choose(() => setModel(v))} width="100%"
                options={LIVE_MODELS.map(m => ({value: m, label: r.models.find(x => x.id === m)!.name}))} />
            </Grid>
          </VStack>

          <VStack gap={4}>
            <VStack gap={1}>
              <Text type="supporting">{question.scheme}</Text>
              <Text type="large" as="p" display="block" textWrap="pretty"><span lang={langOf(version)}>{question.versions[version]}</span></Text>
            </VStack>
            <HStack gap={3} wrap="wrap">
              <Button label={replies.baseline ? `Ask ${name} again` : `Ask ${name}`} variant={replies.baseline ? 'secondary' : 'primary'}
                isLoading={asking === 'baseline'} isDisabled={!!asking} onClick={() => ask('baseline')} />
              {replies.baseline && (
                <Button label="Ask with the official policy" variant={replies.grounded ? 'secondary' : 'primary'}
                  isLoading={asking === 'grounded'} isDisabled={!!asking} onClick={() => ask('grounded')} />
              )}
            </HStack>
          </VStack>

          <VStack gap={6} aria-live="polite">
            {error && <Banner status="warning" title={error} />}
            {(['baseline', 'grounded'] as const).map(c => replies[c] && (
              <Live key={c} title={TITLES[c]} reply={replies[c]} saved={question.answers[c][version][index]} />
            ))}
            {replies.baseline && <OfficialRule question={question} />}
          </VStack>

          <Text type="supporting" as="p" display="block">
            Each reply is made when you press the button, so it can differ from our test. It is not saved and does not change our results. Sarvam 105B can be read in the <Link href={`/questions/?q=${id}`} type="supporting">saved replies</Link>.
          </Text>
        </VStack>
      </LayoutContent>
    } />
  );
}

function Live({title, reply, saved}: {title: string; reply: Reply; saved: Answer}) {
  const {outcome, said, seconds} = reply;
  return (
    <Card padding={5}>
      <VStack gap={3}>
        <HStack hAlign="between" vAlign="center" gap={3} wrap="wrap">
          <Heading level={2}>{title}</Heading>
          {outcome === 'correct'
            ? <Text weight="semibold" hasTabularNumbers>{say(said, outcome)}, correct</Text>
            : <Verdict answer={[said, outcome === 'cutoff' ? 'unparsed' : outcome, '']} />}
        </HStack>
        <Markdown density="compact" headingLevelStart={3} plugins={PLUGINS}>{reply.reply || 'The model sent no text'}</Markdown>
        <HStack gap={3} wrap="wrap">
          <Text type="supporting" hasTabularNumbers>Replied in {seconds.toFixed(1)} seconds</Text>
          <HStack gap={1}><Text type="supporting">In our test:</Text><Verdict answer={saved} /></HStack>
        </HStack>
      </VStack>
    </Card>
  );
}
