import {Text} from '@astryxdesign/core/Text';
import {isWrong, say, type Answer} from '@/lib/results';

/** One final answer. Only a wrong one is red, and the word "wrong" or "old policy" says so without the color. */
export function Verdict({answer}: {answer: Answer}) {
  const [said, outcome] = answer;
  if (!isWrong(answer)) {
    return <Text color={outcome === 'correct' ? 'primary' : 'secondary'} hasTabularNumbers>{say(said, outcome)}</Text>;
  }
  return (
    <Text color="inherit" weight="semibold" hasTabularNumbers style={{color: 'var(--verdict-wrong-text)'}}>
      {say(said, outcome)}, {outcome === 'outdated' ? 'old policy' : 'wrong'}
    </Text>
  );
}
