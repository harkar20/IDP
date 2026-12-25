import { useId } from 'react'

const shapes = {
  overview: (
    <>
      <rect x="3" y="3" width="7" height="7" rx="1.4" />
      <rect x="14" y="3" width="7" height="7" rx="1.4" />
      <rect x="3" y="14" width="7" height="7" rx="1.4" />
      <rect x="14" y="14" width="7" height="7" rx="1.4" />
    </>
  ),
  road: (
    <>
      <path d="M7 3 3 21M17 3l4 18M12 3v3m0 4v4m0 4v3" />
    </>
  ),
  pulse: (
    <>
      <path d="M2 12h5l3-8 4 16 3-8h5" />
    </>
  ),
  pin: (
    <>
      <path d="M19 10c0 5-7 11-7 11S5 15 5 10a7 7 0 1 1 14 0Z" />
      <circle cx="12" cy="10" r="2.2" />
    </>
  ),
  clock: (
    <>
      <circle cx="12" cy="12" r="8.5" />
      <path d="M12 7v5l3.5 2" />
    </>
  ),
  gauge: (
    <>
      <path d="M3 17a9 9 0 1 1 18 0H3Z" />
      <path d="m12 14 4-5M6.5 12l1.3.5M9 7.7l.7 1.4M16.5 13l1.2-.5" />
      <circle cx="12" cy="14" r="1" />
    </>
  ),
  layers: (
    <>
      <path d="m12 3 9 5-9 5-9-5 9-5Zm-9 9 9 5 9-5M3 16l9 5 9-5" />
    </>
  ),
  map: (
    <>
      <path d="m3 5 6-2 6 3 6-2v15l-6 2-6-3-6 2V5Zm6-2v15m6-12v15" />
    </>
  ),
  incident: (
    <>
      <path d="m10.4 4.4-8 14.1a1.6 1.6 0 0 0 1.4 2.4h16.4a1.6 1.6 0 0 0 1.4-2.4l-8-14.1a1.8 1.8 0 0 0-3.2 0Z" />
      <path d="M12 8v5m0 3.5v.2" />
    </>
  ),
  cone: (
    <>
      <path d="m10 3-6 16h16L14 3h-4ZM2 21h20M8 9h8M6 14h12" />
    </>
  ),
  car: (
    <>
      <path d="m5 11 2-6h10l2 6M4 11h16v7H4zM6 18v2m12-2v2M7 14h2m6 0h2" />
    </>
  ),
  signal: (
    <>
      <rect x="7" y="2" width="10" height="17" rx="3" />
      <path d="M12 19v3" />
      <circle cx="12" cy="6" r=".7" />
      <circle cx="12" cy="10.5" r=".7" />
      <circle cx="12" cy="15" r=".7" />
    </>
  ),
  activity: (
    <>
      <path d="M3 18v3m5-9v9m5-14v14m5-18v18" />
    </>
  ),
  arrow: <path d="M4 12h15m-6-6 6 6-6 6" />,
  upRight: <path d="M6 18 18 6M6 6h12v12" />,
  chevron: <path d="m8 10 4 4 4-4" />,
  right: <path d="m9 6 6 6-6 6" />,
  minus: <path d="M5 12h14" />,
  plus: <path d="M5 12h14m-7-7v14" />,
  expand: <path d="M4 9V4h5m6 0h5v5M4 15v5h5m6 0h5v-5" />,
  target: (
    <>
      <circle cx="12" cy="12" r="7" />
      <circle cx="12" cy="12" r="2" />
      <path d="M12 2v3m0 14v3M2 12h3m14 0h3" />
    </>
  ),
  close: <path d="m6 6 12 12M18 6 6 18" />,
  search: (
    <>
      <circle cx="10.5" cy="10.5" r="6.5" />
      <path d="m16 16 5 5" />
    </>
  ),
  sliders: (
    <>
      <path d="M3 7h5m4 0h9M3 17h10m4 0h4" />
      <circle cx="10" cy="7" r="2" />
      <circle cx="15" cy="17" r="2" />
    </>
  ),
  bookmark: <path d="M6 3h12v18l-6-4-6 4V3Z" />,
  network: (
    <>
      <circle cx="5" cy="18" r="2" />
      <circle cx="11" cy="6" r="2" />
      <circle cx="19" cy="15" r="2" />
      <path d="m6 16 4-8m2.5 0 5 5" />
    </>
  ),
}
export function Icon({ name, size = 18, ...props }) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.7"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
      {...props}
    >
      {shapes[name]}
    </svg>
  )
}
export function BrandMark() {
  const id = useId()
  return (
    <svg width="37" height="37" viewBox="0 0 38 38" aria-hidden="true">
      <defs>
        <clipPath id={id}>
          <rect width="38" height="38" rx="8" />
        </clipPath>
      </defs>
      <g clipPath={`url(#${id})`}>
        <rect width="38" height="38" fill="#c6f461" />
        <g fill="none" stroke="#20271d" strokeWidth="3.6" transform="rotate(34 19 19)">
          <path d="M7-7v22c0 8 12 9 12 19v12M14-7v21c0 8 12 9 12 19v13M21-7v20c0 8 12 9 12 19v14" />
        </g>
      </g>
    </svg>
  )
}
