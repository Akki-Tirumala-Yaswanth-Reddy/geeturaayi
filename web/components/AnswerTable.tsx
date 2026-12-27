import {Table, TableBody, TableCell, TableHeader, TableHeaderCell, TableRow} from '@astryxdesign/core/Table';
import {Text} from '@astryxdesign/core/Text';
import {results, type Condition, type Question} from '@/lib/results';
import {Verdict} from './Verdict';

type Props = {question: Question; condition: Condition; versions: string[]; current?: string};

/** The final answer of every model (columns) to every wording (rows) of one question. */
export function AnswerTable({question, condition, versions, current}: Props) {
  return (
    <Table density="compact" aria-label={`Final answers ${condition === 'baseline' ? 'without' : 'with'} the official policy`}>
      <TableHeader>
        <TableRow isHeaderRow>
          <TableHeaderCell scope="col">Asked in</TableHeaderCell>
          {results.models.map(m => <TableHeaderCell key={m.id} scope="col">{m.name}</TableHeaderCell>)}
        </TableRow>
      </TableHeader>
      <TableBody>
        {versions.map(v => (
          <TableRow key={v}>
            <TableCell scope="row"><Text weight={v === current ? 'semibold' : 'normal'}>{results.names[v]}</Text></TableCell>
            {question.answers[condition][v].map((a, i) => <TableCell key={results.models[i].id}><Verdict answer={a} /></TableCell>)}
          </TableRow>
        ))}
      </TableBody>
    </Table>
  );
}
