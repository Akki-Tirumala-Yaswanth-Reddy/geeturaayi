'use client';

import {useMediaQuery} from '@astryxdesign/core/hooks';
import {count, results as r} from '@/lib/results';

type Box = {n: number; x: number; y: number; w: number; h: number; title: string; lines: string[]; isAI?: boolean};
type Arrow = {d: string; label?: string; x?: number; y?: number; anchor?: 'start' | 'middle' | 'end'};
type Drawing = {width: number; height: number; boxes: Box[]; arrows: Arrow[]};

const versions = Object.keys(r.names).length;
const plainAnswers = r.answers.all - r.fix.answers;

const TEXT = {
  questions: {n: 1, title: `${r.answers.questions} questions`, lines: [`${r.answers.schemes} schemes, each with`, 'the right answer'], isAI: true},
  versions: {n: 2, title: `${versions} versions of each`, lines: ['languages, wording,', 'family, 2 controls'], isAI: true},
  documents: {n: 3, title: `${r.documents.length} documents`, lines: ['published by the', 'government']},
  quotes: {n: 4, title: 'Exact quotes', lines: ['picked by Claude,', 'found by code'], isAI: true},
  plain: {n: 5, title: 'Question only', lines: [`${versions} versions`, `${count(plainAnswers)} answers`]},
  ruled: {n: 5, title: 'With the policy', lines: [`${versions - r.controls.length} versions`, `${count(r.fix.answers)} answers`]},
  models: {n: 6, title: `${r.models.length} AI models`, lines: ['same instructions', 'every time'], isAI: true},
  grade: {n: 7, title: 'Fixed rules grade', lines: ['final line against', 'the right answer']},
  measure: {n: 8, title: 'Measures', lines: ['confidently wrong,', 'fixed, flipped']},
  site: {n: 9, title: 'This website', lines: ['findings and', 'every full reply']},
};

// Four columns of 208 with gaps of 64. The bottom row reads right to left, back towards the reader.
const WIDE: Drawing = {
  width: 1026, height: 420,
  boxes: [
    {...TEXT.questions, x: 1, y: 1, w: 208, h: 96}, {...TEXT.versions, x: 273, y: 1, w: 208, h: 96},
    {...TEXT.plain, x: 545, y: 1, w: 208, h: 96}, {...TEXT.models, x: 817, y: 1, w: 208, h: 256},
    {...TEXT.documents, x: 1, y: 161, w: 208, h: 96}, {...TEXT.quotes, x: 273, y: 161, w: 208, h: 96},
    {...TEXT.ruled, x: 545, y: 161, w: 208, h: 96},
    {...TEXT.grade, x: 817, y: 321, w: 208, h: 96}, {...TEXT.measure, x: 545, y: 321, w: 208, h: 96}, {...TEXT.site, x: 273, y: 321, w: 208, h: 96},
  ],
  arrows: [
    {d: 'M209 49H269', label: 'reword', x: 239, y: 40}, {d: 'M481 49H541', label: 'all', x: 511, y: 40}, {d: 'M753 49H813', label: 'ask', x: 783, y: 40},
    {d: 'M377 97V129H649V157', label: 'the same questions, without the controls', x: 513, y: 121},
    {d: 'M209 209H269', label: 'quote', x: 239, y: 200}, {d: 'M481 209H541', label: 'add', x: 511, y: 200}, {d: 'M753 209H813', label: 'ask', x: 783, y: 200},
    {d: 'M921 257V317', label: 'replies', x: 933, y: 291, anchor: 'start'},
    {d: 'M817 369H757', label: 'grades', x: 787, y: 360}, {d: 'M545 369H485', label: 'figures', x: 515, y: 360},
  ],
};

// Two columns of 159 for phones: questions on the left, official documents on the right.
const NARROW: Drawing = {
  width: 342, height: 728,
  boxes: [
    {...TEXT.questions, x: 1, y: 1, w: 158, h: 96}, {...TEXT.documents, x: 183, y: 1, w: 158, h: 96},
    {...TEXT.versions, x: 1, y: 137, w: 158, h: 96}, {...TEXT.quotes, x: 183, y: 137, w: 158, h: 96},
    {...TEXT.plain, x: 1, y: 289, w: 158, h: 96}, {...TEXT.ruled, x: 183, y: 289, w: 158, h: 96},
    {...TEXT.models, x: 1, y: 425, w: 340, h: 76, lines: ['same instructions every time']},
    {...TEXT.grade, x: 1, y: 541, w: 340, h: 76, lines: ['final line against the right answer']},
    {...TEXT.measure, x: 1, y: 657, w: 158, h: 70, lines: ['figures']}, {...TEXT.site, x: 183, y: 657, w: 158, h: 70, lines: ['every full reply']},
  ],
  arrows: [
    {d: 'M80 97V133', label: 'reword', x: 90, y: 120, anchor: 'start'}, {d: 'M262 97V133', label: 'quote', x: 272, y: 120, anchor: 'start'},
    {d: 'M60 233V285', label: 'all', x: 50, y: 264, anchor: 'end'}, {d: 'M100 233V261H222V285', label: 'no controls', x: 110, y: 253, anchor: 'start'},
    {d: 'M290 233V285', label: 'add', x: 300, y: 264, anchor: 'start'},
    {d: 'M80 385V421', label: 'ask', x: 90, y: 408, anchor: 'start'}, {d: 'M262 385V421', label: 'ask', x: 272, y: 408, anchor: 'start'},
    {d: 'M171 501V537', label: 'replies', x: 181, y: 524, anchor: 'start'}, {d: 'M80 617V653', label: 'grades', x: 90, y: 640, anchor: 'start'},
    {d: 'M159 692H179'},
  ],
};

const LABEL = `Architecture. ${r.answers.questions} questions become ${versions} versions each. They are asked twice, once alone and once with exact quotes from ${r.documents.length} official documents. `
  + `${r.models.length} AI models reply, fixed rules grade the replies, and the figures and full replies go to this website. AI wrote and reworded the questions, picked the quotes and gave the answers.`;

export function Architecture() {
  const isNarrow = useMediaQuery('(max-width: 899px)');
  const {width, height, boxes, arrows} = isNarrow ? NARROW : WIDE;
  return (
    <svg role="img" aria-label={LABEL} viewBox={`0 0 ${width} ${height}`} width="100%" fontFamily="inherit"
      style={{display: 'block', maxWidth: isNarrow ? 440 : width, height: 'auto', color: 'var(--color-text-primary)'}}>
      <defs>
        <marker id="arrow" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="8" markerHeight="8" markerUnits="userSpaceOnUse" orient="auto">
          <path d="M0 0L8 4L0 8Z" fill="var(--color-text-secondary)" />
        </marker>
      </defs>
      {arrows.map(a => (
        <g key={a.d}>
          <path d={a.d} fill="none" stroke="var(--color-text-secondary)" strokeWidth="1.5" markerEnd="url(#arrow)" />
          {a.label && <text x={a.x} y={a.y} textAnchor={a.anchor ?? 'middle'} fontSize="12" fill="var(--color-text-secondary)">{a.label}</text>}
        </g>
      ))}
      {boxes.map(b => (
        <g key={b.title}>
          <rect x={b.x} y={b.y} width={b.w} height={b.h} rx="12" strokeWidth={b.isAI ? 2 : 1}
            fill="var(--color-background-card)" stroke={b.isAI ? 'var(--color-accent)' : 'var(--color-border-emphasized)'} />
          <text x={b.x + 14} y={b.y + 28} fontSize="15" fontWeight="600" fill="currentColor">{b.n}. {b.title}</text>
          {b.lines.map((line, i) => (
            <text key={line} x={b.x + 14} y={b.y + 52 + 18 * i} fontSize="13" fill="var(--color-text-secondary)">{line}</text>
          ))}
        </g>
      ))}
    </svg>
  );
}
