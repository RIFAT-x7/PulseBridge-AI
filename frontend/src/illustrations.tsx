import { useId } from 'react'
import type { Mode, Txt } from './types'

export function InstrumentPlate() {
  const grid = useId()
  return (
    <svg viewBox="0 0 500 310" className="instrument" aria-hidden="true">
      <defs>
        <pattern id={grid} width="22" height="22" patternUnits="userSpaceOnUse">
          <circle cx="1" cy="1" r="1.15" fill="#698d80" />
        </pattern>
      </defs>
      <rect width="500" height="310" fill={'url(#' + grid + ')'} opacity=".5" />
      <g fill="none" stroke="#90ac9d" strokeWidth="1" opacity=".6">
        <ellipse cx="288" cy="159" rx="130" ry="105" strokeDasharray="3 6" />
        <ellipse cx="288" cy="159" rx="152" ry="120" strokeDasharray="1 7" />
        <path d="M53 170h65m7-5v10m256 12h49m-27-7v12" />
      </g>
      <g
        transform="translate(12 2) rotate(-15 272 138)"
        strokeLinecap="round"
        strokeLinejoin="round"
      >
        <path
          d="M181 77c0 55 2 98 51 101 43 1 49-43 49-100"
          fill="none"
          stroke="#102f2d"
          strokeWidth="15"
          transform="translate(3 5)"
        />
        <path
          d="M182 76c0 56 4 97 50 100 43 1 49-43 49-99"
          fill="none"
          stroke="#b9d3c0"
          strokeWidth="8"
        />
        <path
          d="M181 80c0-19 5-35 23-43m78 45c0-21-5-36-23-43"
          fill="none"
          stroke="#dee4d3"
          strokeWidth="5"
        />
        <path d="m199 39 10-5m53 5-11-5" fill="none" stroke="#e3b663" strokeWidth="11" />
        <path
          d="M232 178v19c0 66 92 78 119 24 16-32 8-61 3-78"
          fill="none"
          stroke="#102f2d"
          strokeWidth="18"
          transform="translate(2 4)"
        />
        <path
          d="M232 177v19c0 66 92 78 119 24 16-32 8-61 3-78"
          fill="none"
          stroke="#78a995"
          strokeWidth="12"
        />
        <path d="M232 179v17c0 58 73 69 104 37" fill="none" stroke="#bad2b8" strokeWidth="1.8" />
        <ellipse
          cx="351"
          cy="119"
          rx="32"
          ry="36"
          fill="#1a3935"
          stroke="#d1d4bc"
          strokeWidth="4"
        />
        <ellipse
          cx="348"
          cy="114"
          rx="29"
          ry="32"
          fill="#93ac98"
          stroke="#dfdfc6"
          strokeWidth="3"
        />
        <ellipse
          cx="348"
          cy="114"
          rx="22"
          ry="24"
          fill="#577e6f"
          stroke="#b6c6ad"
          strokeWidth="1.5"
        />
        <path d="M331 115h8l4-8 5 15 5-12 4 5h8" fill="none" stroke="#e3ca8b" strokeWidth="2.2" />
      </g>
    </svg>
  )
}
export function Placement({ mode, site, t }: { mode: Mode; site: string; t: Txt }) {
  const id = useId()
  const point = (
    {
      AV: [96, 76],
      PV: [114, 76],
      TV: [115, 102],
      MV: [134, 106],
      'posterior-left': [84, 103],
      'posterior-right': [128, 103],
    } as Record<string, number[]>
  )[site] || [106, 91]
  return (
    <figure className="placement">
      <svg
        viewBox="0 0 212 152"
        role="img"
        aria-label={t('Schematic placement guide', 'অবস্থান নির্দেশক চিত্র')}
      >
        <defs>
          <pattern id={id} width="12" height="12" patternUnits="userSpaceOnUse">
            <path d="M12 0H0v12" fill="none" stroke="#cfdbcf" strokeWidth=".7" />
          </pattern>
        </defs>
        <rect width="212" height="152" fill={'url(#' + id + ')'} />
        <path
          d="M89 8v16c-5 6-24 6-33 14-9 8-11 25-14 49l-7 44h15l12-46 6 57h76l6-57 12 46h15l-7-44c-3-24-5-41-14-49-9-8-28-8-33-14V8"
          fill="#f5f6e9"
          stroke="#608678"
          strokeWidth="1.7"
        />
        {mode === 'heart' ? (
          <g stroke="#a8bcaa" fill="none" strokeWidth="1.8">
            <path d="m68 45 23 2 15 8 15-8 23-2M106 54v52" />
            {[0, 1, 2, 3, 4].map((n) => (
              <path
                key={n}
                d={
                  'M69 ' +
                  (60 + n * 9) +
                  'Q90 ' +
                  (62 + n * 10) +
                  ' 101 ' +
                  (68 + n * 8) +
                  'M111 ' +
                  (68 + n * 8) +
                  'Q122 ' +
                  (62 + n * 10) +
                  ' 143 ' +
                  (60 + n * 9)
                }
              />
            ))}
          </g>
        ) : (
          <g fill="#d4e0cf" stroke="#9eb5a1" strokeWidth="1.3">
            <path d="M101 53Q86 43 74 65T71 112Q83 122 99 111Z" />
            <path d="M111 53q15-10 27 12t3 47q-12 10-28-1z" />
            <path d="M106 31v91" fill="none" strokeDasharray="4 3" />
          </g>
        )}
        <circle cx={point[0]} cy={point[1]} r="12" fill="#227660" opacity=".2" />
        <circle cx={point[0]} cy={point[1]} r="6" fill="#166d55" stroke="white" strokeWidth="2" />
      </svg>
      <figcaption>
        {mode === 'heart'
          ? t('Anterior view · facing you', 'সামনের দৃশ্য · মুখোমুখি')
          : t('Posterior view · from behind', 'পেছনের দৃশ্য')}
      </figcaption>
    </figure>
  )
}
