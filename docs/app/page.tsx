import { DocHarvestHome } from '@/components/DocHarvestHome';
import { INDEX_DATA, MANIFEST } from '@/lib/indexData';

export default function Page() {
  const sample = MANIFEST.captures.find((capture) => capture.id === 'pi.dev');

  return <DocHarvestHome indexData={INDEX_DATA} sample={sample} />;
}
