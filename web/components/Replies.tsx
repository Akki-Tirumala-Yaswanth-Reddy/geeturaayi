'use client';

import {useEffect, useState} from 'react';
import {Banner} from '@astryxdesign/core/Banner';
import {Markdown} from '@astryxdesign/core/Markdown';
import {markdownSoftBreaksPlugin} from '@astryxdesign/core/Markdown/plugins';
import {HStack, VStack} from '@astryxdesign/core/Stack';
import {Heading, Text} from '@astryxdesign/core/Text';
import {results as r, type Answer} from '@/lib/results';
import {Verdict} from './Verdict';

const PLUGINS = [markdownSoftBreaksPlugin];

type Loaded = {question: string; replies?: Record<string, string>};

/** What each model wrote, word for word, next to how it was graded. */
export function Replies({question, answers, title}: {question: string; answers: Answer[]; title: string}) {
  const [loaded, setLoaded] = useState<Loaded>();

  useEffect(() => {
    const stop = new AbortController();
    fetch(`/replies/${question}.json`, {signal: stop.signal})
      .then(res => (res.ok ? res.json() : Promise.reject(new Error(res.statusText))))
      .then((replies: Record<string, string>) => setLoaded({question, replies}))
      .catch(() => { if (!stop.signal.aborted) setLoaded({question}); });
    return () => stop.abort();
  }, [question]);

  const now = loaded?.question === question ? loaded : undefined;
  return (
    <VStack gap={4}>
      <Heading level={2}>{title}</Heading>
      <Banner status="warning" title="Some replies contain false advice" description="They are shown word for word as evidence. Do not act on them or call phone numbers in them. The right answer and its official source are above." />
      {now && !now.replies ? <Text color="secondary">The replies could not be loaded. Reload the page to try again.</Text> : answers.map((a, i) => (
        <VStack key={r.models[i].id} gap={1}>
          <HStack gap={3} vAlign="center">
            <Heading level={3}>{r.models[i].name}</Heading>
            <Verdict answer={a} />
          </HStack>
          {now?.replies ? <Markdown density="compact" headingLevelStart={4} plugins={PLUGINS}>{now.replies[a[2]]}</Markdown> : <Text color="secondary">Loading</Text>}
        </VStack>
      ))}
    </VStack>
  );
}
