import type {Metadata} from 'next';
import {TryIt} from '@/components/TryIt';

export const metadata: Metadata = {title: 'Try it live'};

export default function Page() {
  return <TryIt />;
}
