import { isSampleContent } from "../api";

/**
 * Small label shown while placeholder content is in use.
 * Pass `sample` when the page knows better (for example a lesson whose words are all verified).
 */
export default function SampleTag({ sample }: { sample?: boolean }) {
  if (!(sample ?? isSampleContent())) return null;
  return <span className="sample-tag">Sample content</span>;
}
