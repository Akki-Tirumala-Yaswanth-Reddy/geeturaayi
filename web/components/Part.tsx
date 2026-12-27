import type {ReactNode} from 'react';
import {VStack} from '@astryxdesign/core/Stack';
import {Heading, Text} from '@astryxdesign/core/Text';

/** A titled section with its one-paragraph summary. */
export function Part({title, lead, children}: {title: string; lead: ReactNode; children: ReactNode}) {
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
