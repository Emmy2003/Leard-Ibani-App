import { isSampleContent } from "../api";

/** Small label shown while placeholder content is in use. */
export default function SampleTag() {
  if (!isSampleContent()) return null;
  return <span className="sample-tag">Sample content</span>;
}
