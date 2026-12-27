'use client';

import {HStack, VStack} from '@astryxdesign/core/Stack';
import {Text} from '@astryxdesign/core/Text';
import {Tooltip} from '@astryxdesign/core/Tooltip';
import {pct, pct1, type Shares} from '@/lib/results';

const PARTS = [
  {key: 'wrong', name: 'Confidently wrong'},
  {key: 'unsure', name: 'Unsure or no answer'},
  {key: 'correct', name: 'Correct'},
] as const;

export function Legend() {
  return (
    <HStack gap={4} wrap="wrap">
      {PARTS.map(p => (
        <HStack key={p.key} gap={2} vAlign="center">
          <HStack width={12} height={12} style={{background: `var(--verdict-${p.key})`, borderRadius: 'var(--radius-inner)'}} />
          <Text type="supporting">{p.name}</Text>
        </HStack>
      ))}
    </HStack>
  );
}

/** One full bar: wrong starts at the left edge, so wrong answers can be compared down the page. */
export function ShareBar({label, shares}: {label: string; shares: Shares}) {
  const hasLabel = (key: keyof Shares) => key !== 'wrong' && shares[key] >= 15; // wrong has its own column on the left
  return (
    <HStack gap={3} vAlign="center">
      <HStack width={104} style={{flexShrink: 0}}><Text type="supporting">{label}</Text></HStack>
      <HStack width={40} hAlign="end" style={{flexShrink: 0, color: 'var(--verdict-wrong-text)'}}>
        <Text color="inherit" weight="semibold" hasTabularNumbers>{pct(shares.wrong)}</Text>
      </HStack>
      <HStack gap={0.5} height={28} width="100%" role="img"
        aria-label={`${label}: ${PARTS.map(p => `${p.name} ${pct(shares[p.key])}`).join(', ')}`}
        style={{borderRadius: 'var(--radius-inner)', overflow: 'hidden'}}>
        {PARTS.filter(p => shares[p.key] > 0).map(p => (
          <Tooltip key={p.key} content={`${p.name}: ${shares[p.key].toFixed(1)}%`} focusTrigger="never">
            <HStack height="100%" vAlign="center" data-share={shares[p.key]}
              style={{flex: `${shares[p.key]} 1 0`, minWidth: 0, background: `var(--verdict-${p.key})`, color: `var(--verdict-on-${p.key})`}}>
              {/* The inset sits on the label: padding on the segment itself would stretch it past its share. */}
              {hasLabel(p.key) && <HStack paddingInline={2}><Text color="inherit" weight="medium" hasTabularNumbers>{pct(shares[p.key])}</Text></HStack>}
            </HStack>
          </Tooltip>
        ))}
      </HStack>
    </HStack>
  );
}

type Row = {name: string; rate: number; note: string; tone: 'lead' | 'plain' | 'control'};
const TONES = {lead: 'var(--color-accent)', plain: 'var(--verdict-unsure)', control: 'var(--verdict-correct)'};

export function RateBars({rows, max}: {rows: Row[]; max: number}) {
  return (
    <VStack gap={2} as="ul" style={{listStyle: 'none', margin: 0, padding: 0}}>
      {rows.map(r => (
        <Tooltip key={r.name} content={r.note} focusTrigger="never">
          <HStack as="li" gap={3} vAlign="center">
            <HStack width={184} style={{flexShrink: 0}}><Text weight={r.tone === 'lead' ? 'semibold' : 'normal'}>{r.name}</Text></HStack>
            <HStack gap={2} vAlign="center" width="100%">
              <HStack height={16} data-share={r.rate} style={{width: `calc((100% - var(--spacing-10) - var(--spacing-4)) * ${r.rate / max})`, flexShrink: 0, background: TONES[r.tone], borderRadius: '0 var(--radius-inner) var(--radius-inner) 0'}} />
              <Text weight={r.tone === 'lead' ? 'semibold' : 'normal'} hasTabularNumbers>{pct1(r.rate)}</Text>
            </HStack>
          </HStack>
        </Tooltip>
      ))}
    </VStack>
  );
}
