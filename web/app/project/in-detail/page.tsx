import type {Metadata} from 'next';
import {InDetail} from '@/components/InDetail';

export const metadata: Metadata = {title: 'In detail'};

export default function Page() {
  return <InDetail />;
}
