import type { CSSProperties } from "react";

interface IconProps {
  size?: number;
  style?: CSSProperties;
  className?: string;
}

const base = (size: number) => ({
  width: size,
  height: size,
  viewBox: "0 0 16 16",
  fill: "none",
  stroke: "currentColor",
  strokeWidth: 1.5,
  strokeLinecap: "round" as const,
  strokeLinejoin: "round" as const,
  flexShrink: 0,
});

export function IconChevronRight({ size = 14, style, className }: IconProps) {
  return (
    <svg {...base(size)} style={style} className={className}>
      <path d="M6 3.5L10.5 8L6 12.5" />
    </svg>
  );
}

export function IconChevronDown({ size = 14, style, className }: IconProps) {
  return (
    <svg {...base(size)} style={style} className={className}>
      <path d="M3.5 6L8 10.5L12.5 6" />
    </svg>
  );
}

export function IconChevronUp({ size = 14, style, className }: IconProps) {
  return (
    <svg {...base(size)} style={style} className={className}>
      <path d="M3.5 10L8 5.5L12.5 10" />
    </svg>
  );
}

export function IconFolder({ size = 14, style, className }: IconProps) {
  return (
    <svg {...base(size)} style={style} className={className}>
      <path d="M2 4.5A1.5 1.5 0 0 1 3.5 3h2.6l1.4 1.5h5A1.5 1.5 0 0 1 14 6v5.5a1.5 1.5 0 0 1-1.5 1.5h-9A1.5 1.5 0 0 1 2 11.5V4.5Z" />
    </svg>
  );
}

export function IconFile({ size = 14, style, className }: IconProps) {
  return (
    <svg {...base(size)} style={style} className={className}>
      <path d="M4 2.5h5.5L12.5 5.5v8a1 1 0 0 1-1 1h-7a1 1 0 0 1-1-1v-10a1 1 0 0 1 1-1Z" />
      <path d="M9 2.5v3.5h3.5" />
    </svg>
  );
}

export function IconCheck({ size = 13, style, className }: IconProps) {
  return (
    <svg {...base(size)} style={style} className={className}>
      <path d="M3 8.5L6.5 12L13 4.5" />
    </svg>
  );
}

export function IconX({ size = 13, style, className }: IconProps) {
  return (
    <svg {...base(size)} style={style} className={className}>
      <path d="M4 4l8 8M12 4l-8 8" />
    </svg>
  );
}

export function IconLock({ size = 13, style, className }: IconProps) {
  return (
    <svg {...base(size)} style={style} className={className}>
      <rect x="3.5" y="7" width="9" height="6.5" rx="1" />
      <path d="M5.5 7V5a2.5 2.5 0 0 1 5 0v2" />
    </svg>
  );
}

export function IconUnlock({ size = 13, style, className }: IconProps) {
  return (
    <svg {...base(size)} style={style} className={className}>
      <rect x="3.5" y="7" width="9" height="6.5" rx="1" />
      <path d="M5.5 7V5a2.5 2.5 0 0 1 4.7-1.1" />
    </svg>
  );
}

export function IconPlay({ size = 13, style, className }: IconProps) {
  return (
    <svg {...base(size)} style={style} className={className}>
      <path d="M4.5 3.5L12.5 8L4.5 12.5V3.5Z" />
    </svg>
  );
}

export function IconStop({ size = 13, style, className }: IconProps) {
  return (
    <svg {...base(size)} style={style} className={className}>
      <rect x="4" y="4" width="8" height="8" rx="1" />
    </svg>
  );
}

export function IconCopy({ size = 13, style, className }: IconProps) {
  return (
    <svg {...base(size)} style={style} className={className}>
      <rect x="5.5" y="5.5" width="7.5" height="7.5" rx="1" />
      <path d="M3 10.5V3.5a1 1 0 0 1 1-1h7" />
    </svg>
  );
}

export function IconDownload({ size = 13, style, className }: IconProps) {
  return (
    <svg {...base(size)} style={style} className={className}>
      <path d="M8 2.5v7.5M5 7.5L8 10.5L11 7.5M3 13h10" />
    </svg>
  );
}

export function IconRefresh({ size = 13, style, className }: IconProps) {
  return (
    <svg {...base(size)} style={style} className={className}>
      <path d="M13 4.5v3.5H9.5" />
      <path d="M12.8 8A5 5 0 1 0 11.5 11.5" />
    </svg>
  );
}

export function IconPlus({ size = 13, style, className }: IconProps) {
  return (
    <svg {...base(size)} style={style} className={className}>
      <path d="M8 3.5v9M3.5 8h9" />
    </svg>
  );
}

export function IconTerminal({ size = 13, style, className }: IconProps) {
  return (
    <svg {...base(size)} style={style} className={className}>
      <path d="M3 5l3.5 3L3 11M8 11h5" />
    </svg>
  );
}

export function IconBookmark({ size = 12, style, className }: IconProps) {
  return (
    <svg {...base(size)} style={style} className={className}>
      <path d="M4.5 2.5h7v11L8 11l-3.5 2.5v-11Z" />
    </svg>
  );
}

export function IconSliders({ size = 13, style, className }: IconProps) {
  return (
    <svg {...base(size)} style={style} className={className}>
      <path d="M2.5 4.5h11M2.5 8h11M2.5 11.5h11" />
      <circle cx="6" cy="4.5" r="1.3" fill="var(--bg)" />
      <circle cx="10.5" cy="8" r="1.3" fill="var(--bg)" />
      <circle cx="5" cy="11.5" r="1.3" fill="var(--bg)" />
    </svg>
  );
}
