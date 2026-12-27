import type {Metadata} from 'next';
import {Project} from '@/components/Project';

export const metadata: Metadata = {title: 'Project'};

export default function Page() {
  return <Project />;
}
