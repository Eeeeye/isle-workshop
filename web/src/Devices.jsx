import React from 'react'

// Split seal with the sun, cliff and water lines carved out of one field.
export function Seal({ className = '' }) {
  return (
    <svg
      className={'seal ' + className}
      width="36"
      height="37"
      viewBox="0 0 40 42"
      aria-hidden="true"
      fill="none"
    >
      <path
        d="M2 3 9 2 14 2.4 19 2 28 2.2 37 1.6 38 6.4 37.6 12 38 15.7 37.6 30 38.1 39 34 40 29.3 39.6 21 40 12 39.7 9 40 2.4 39.4 2 35 2.4 30 1.8 26 2 8Z"
        fill="currentColor"
      />
      <g stroke="#fff9e9" strokeLinecap="square" strokeLinejoin="round">
        <path
          d="M6.7 9.5V23L12 22.8 12 7 M12 22.8 17.4 22.5 17.4 10.3 M23.3 6.7V16.8L33 16.7 32.7 24.8 29.6 25 M23.4 9.2 32 9M22 21.8h5.3"
          strokeWidth="2.25"
        />
        <path
          d="M6.6 29.7c3.5 0 4-2.9 8-2.9s4.4 3.6 8.4 3.6 5.6-1.7 9.7-1.4M6.6 34.3c3 0 4-2.5 7.6-2.5s5.1 3 8.8 3 6.3-1.7 9.5-1.3"
          strokeWidth="1.8"
        />
      </g>
    </svg>
  )
}

export function TypeMark({ kind }) {
  return (
    <svg
      width="34"
      height="34"
      viewBox="0 0 40 40"
      aria-hidden="true"
      fill="none"
      stroke="currentColor"
      strokeLinecap="round"
      strokeLinejoin="round"
      strokeWidth="1.3"
    >
      {kind === 'pendant' ? (
        <>
          <path d="m13 3 6 7m2 0 6-7 M18 14v-3a2 2 0 0 1 4 0v3" />
          <circle cx="20" cy="24" r="11.4" />
          <circle cx="20" cy="24" r="9.2" strokeWidth=".8" />
          {Array.from({ length: 6 }, (_, i) => (
            <path
              key={i}
              strokeWidth="1"
              transform={'rotate(' + 60 * i + ' 20 24)'}
              d="M20 16.5Q24 20 20 22.6Q16 20 20 16.5Z"
            />
          ))}
        </>
      ) : (
        <>
          <path d="M3 13 22 5.5 37 12 18 20 3 13V27L18 35 37 26V12M3 18.4l15 7.1L37 17M18 20v15" />
          <path d="M9 13 22 8 31 12.2 18 17 9 13Z" strokeWidth=".9" />
          <path d="M25.2 21.6v4.3l4.3-2v-4.2" />
        </>
      )}
    </svg>
  )
}

const marks = {
  current:
    'M1 22C4 10 14 10 12 5Q22 9 18 20C22 14 23 14 26 14C36 16 35 29 25 28Q18 27 23 22Q25 20 28 23 M2 27Q8 21 8 19Q12 23 11 26',
  lotus:
    'M17 27Q6 15 17 4Q28 15 17 27ZM17 27Q3 26 3 12Q15 15 17 27ZM17 27Q31 26 31 12Q19 15 17 27ZM17 27Q12 32 3 24M17 27Q22 32 31 24',
  wing: 'M4 29 22 12 M8 25C7 8 20 8 29 4Q28 11 25 15L19 17L23 18L17 22L12 22L10 25Z',
  star: 'M17 2 20 12 30 9 23 17 30 25 20 22 17 32 14 22 4 25 11 17 4 9 14 12Z M17 12 21 17 17 22 13 17Z',
  bud: 'M16 31Q16 15 22 5M18 18Q19 10 6 6Q8 17 18 18M17 24Q23 15 30 16Q24 25 17 24M16 29Q11 22 4 22Q9 29 16 29',
  cloud:
    'M14 23H7C0 23 1 12 9 13C10 2 26 3 26 14C35 13 34 24 27 24H19C10 22 14 14 18 14Q23 14 21 18M8 28H28',
  auto: 'M4 10V4H10M24 4H30V10M30 24V30H24M10 30H4V24M8 23 15 15 20 20 25 16 29 22M22 10a2.4 2.4 0 1 0 .1 0Z',
}
export function Motif({ id }) {
  return (
    <svg
      aria-hidden="true"
      width="29"
      height="29"
      viewBox="0 0 34 34"
      stroke="currentColor"
      fill="none"
      strokeWidth="1.45"
      strokeLinejoin="round"
      strokeLinecap="round"
    >
      <path d={marks[id]} />
    </svg>
  )
}
export function Cut({ id }) {
  const d = {
    auto: 'M2 11H6M9 11H13M16 11H20M23 11H27',
    lace: 'M1 14C9 -7 17 25 27 7M1 17C9 -4 17 28 27 10',
    soft: 'M1 15Q14 -6 27 15',
    facet: 'M1 15 8 6 17 15 27 5',
  }[id]
  return (
    <svg
      aria-hidden="true"
      width="24"
      height="18"
      viewBox="0 0 28 21"
      stroke="currentColor"
      fill="none"
      strokeWidth={id === 'lace' ? 1.1 : 1.6}
      strokeLinecap="round"
    >
      <path d={d} />
    </svg>
  )
}
