import type {Metadata} from 'next';
import {Suspense} from 'react';
import {Questions} from '@/components/Questions';

export const metadata: Metadata = {title: 'Questions'};

export default function Page() {
  return (
    <Suspense>
      <Questions />
    </Suspense>
  );
}
