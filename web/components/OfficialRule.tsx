import {Blockquote} from '@astryxdesign/core/Blockquote';
import {VStack} from '@astryxdesign/core/Stack';
import {Link} from '@astryxdesign/core/Link';
import {Text} from '@astryxdesign/core/Text';
import {say, type Question} from '@/lib/results';

/** The right answer with the government's own words, down to the page and line. */
export function OfficialRule({question}: {question: Question}) {
  return (
    <VStack gap={3}>
      <Text weight="semibold">Right answer: {say(question.gold)}</Text>
      {question.cite.map(c => (
        <Blockquote key={c.quote} cite={<Link href={c.url} isExternalLink type="supporting">{c.where}</Link>}>{c.quote}</Blockquote>
      ))}
    </VStack>
  );
}
