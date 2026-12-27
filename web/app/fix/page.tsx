import type {Metadata} from 'next';
import {Fix} from '@/components/Fix';

export const metadata: Metadata = {title: 'The fix'};

export default function Page() {
  return <Fix />;
}
