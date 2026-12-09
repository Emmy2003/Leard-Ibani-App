import { LogoMark } from "./Logo";

export default function LogoLoader() {
  return (
    <div className="logo-loader" role="status" aria-live="polite" aria-label="Loading Learn Ibani">
      <div className="logo-loader-inner">
        <span className="logo-loader-ring" aria-hidden="true" />
        <span className="logo-mark">
          <LogoMark size={62} tone="onDark" />
        </span>
      </div>
    </div>
  );
}
