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

type Loaded = {keys: string; replies?: Record<string, string>; error?: string};

/** What each model wrote, word for word. Only works while `npm run dev` runs, see app/replies/route.local.ts. */
export function Replies({answers, title}: {answers: Answer[]; title: string}) {
  const keys = answers.map(a => a[2]).join();
  const [loaded, setLoaded] = useState<Loaded>();

  useEffect(() => {
    const stop = new AbortController();
    fetch(`/replies/?keys=${keys}`, {signal: stop.signal})
      .then(res => res.json())
      .then((body: Omit<Loaded, 'keys'>) => setLoaded({keys, ...body}))
      .catch(() => { if (!stop.signal.aborted) setLoaded({keys, error: 'The replies could not be loaded. Reload the page to try again.'}); });
    return () => stop.abort();
  }, [keys]);

  const now = loaded?.keys === keys ? loaded : undefined;
  return (
    <VStack gap={4}>
      <VStack gap={1}>
        <Heading level={2}>{title}</Heading>
        <Text type="supporting" as="p" display="block">Word for word, and some replies contain false advice. You see this because the dashboard is running on your computer. It is not in the published site.</Text>
      </VStack>
      {now?.error ? <Banner status="info" title={now.error} /> : answers.map((a, i) => (
        <VStack key={r.models[i].id} gap={1}>
          <HStack gap={3} vAlign="center">
            <Heading level={3}>{r.models[i].name}</Heading>
            <Verdict answer={a} />
          </HStack>
          {now?.replies ? <Markdown density="compact" headingLevelStart={4} plugins={PLUGINS}>{now.replies[a[2]] ?? 'This reply is not in the saved run.'}</Markdown> : <Text color="secondary">Loading</Text>}
        </VStack>
      ))}
    </VStack>
  );
}
