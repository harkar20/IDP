import { useEffect, useRef, useState } from 'react'
import dataset from './data/torino-validation.json'
import { Icon } from './Icons.jsx'
import './DetectorTrial.css'

const { report, days } = dataset
const dates = Object.keys(days).sort()
const scores = report.scores.validation
const dateFormat = new Intl.DateTimeFormat('en-GB', {
  day: 'numeric',
  month: 'short',
  year: 'numeric',
  timeZone: 'UTC',
})
const showDate = (date) => dateFormat.format(new Date(date.slice(0, 10) + 'T12:00:00Z'))
const hourLabel = (hour) => String(hour).padStart(2, '0') + ':00'
const series = [
  { key: 'measured', name: 'Measured', color: '#caed77' },
  { key: 'forecast', name: 'Forecast', color: '#81cfe7' },
  { key: 'baseline', name: 'Baseline', color: '#f0bb80' },
]
const speeds = Object.values(days)
  .flat()
  .flatMap((row) => series.map((s) => row[s.key]))
const lower = Math.floor(Math.min(...speeds) / 5) * 5
const upper = Math.max(lower + 5, Math.ceil(Math.max(...speeds) / 5) * 5)

function SpeedChart({ rows, selected, select, visible }) {
  const container = useRef(null)
  const [width, setWidth] = useState(700)
  useEffect(() => {
    const observer = new ResizeObserver(([entry]) => setWidth(Math.max(240, entry.contentRect.width)))
    observer.observe(container.current)
    return () => observer.disconnect()
  }, [])
  const left = 32,
    right = width - 16,
    top = 18,
    bottom = 196
  const x = (hour) => left + (hour / 23) * (right - left)
  const y = (value) => bottom - ((value - lower) / (upper - lower)) * (bottom - top)
  const current = rows[selected]
  function pick(event) {
    const rect = event.currentTarget.getBoundingClientRect()
    const pos = ((event.clientX - rect.left) * width) / rect.width
    select(
      rows.reduce(
        (best, row, i) => (Math.abs(x(row.hour) - pos) < Math.abs(x(rows[best].hour) - pos) ? i : best),
        0,
      ),
    )
  }
  return (
    <div ref={container} className="trial-chart">
      <svg
        viewBox={`0 0 ${width} 225`}
        role="img"
        aria-label="Hourly averages of target speeds by forecast issue hour, in kilometers per hour"
        onPointerDown={pick}
        onPointerMove={(e) => {
          if (e.buttons === 1) pick(e)
        }}
      >
        {Array.from({ length: (upper - lower) / 5 + 1 }, (_, i) => lower + i * 5).map((value) => (
          <g key={value}>
            <line x1={left} x2={right} y1={y(value)} y2={y(value)} stroke="#435049" strokeDasharray="3 5" />
            <text x={left - 8} y={y(value) + 4} textAnchor="end">
              {value}
            </text>
          </g>
        ))}
        {[0, 6, 12, 18, 23].map((hour) => (
          <text key={hour} x={x(hour)} y={bottom + 21} textAnchor="middle">
            {hourLabel(hour)}
          </text>
        ))}
        <line
          x1={x(current.hour)}
          x2={x(current.hour)}
          y1={top}
          y2={bottom}
          stroke="#9ba79c"
          strokeDasharray="2 4"
        />
        {series
          .filter((s) => visible.includes(s.key))
          .map((s) => (
            <g key={s.key}>
              <path
                fill="none"
                stroke={s.color}
                strokeWidth="2.3"
                strokeLinejoin="round"
                strokeDasharray={s.key === 'baseline' ? '3 5' : s.key === 'forecast' ? '8 3' : undefined}
                d={rows
                  .map(
                    (row, i) =>
                      (i === 0 || row.hour !== rows[i - 1].hour + 1 ? 'M' : 'L') +
                      x(row.hour) +
                      ',' +
                      y(row[s.key]),
                  )
                  .join(' ')}
              />
              <circle
                cx={x(current.hour)}
                cy={y(current[s.key])}
                r="4.2"
                fill={s.color}
                stroke="#232b26"
                strokeWidth="2"
              />
            </g>
          ))}
      </svg>
    </div>
  )
}

function Accuracy() {
  const reference = scores.historicalMaeKmh
  const improvement = (100 * (reference - scores.maeKmh)) / reference
  const scale = Math.max(reference, scores.maeKmh)
  return (
    <section className="panel trial-accuracy">
      <div className="panel-title">
        <Icon name="gauge" />
        <h2>Forecast accuracy</h2>
      </div>
      <p>
        Mean absolute error on {report.partitionRows.validation.toLocaleString('en-GB')} validation forecasts.
      </p>
      {[
        ['Random forest', scores.maeKmh],
        ['Weekday & time baseline', reference],
      ].map(([label, value], index) => (
        <div className="accuracy-row" key={label}>
          <div>
            {label}
            <strong>
              {value.toFixed(2)} <small>km/h</small>
            </strong>
          </div>
          <div className="error-track">
            <i style={{ width: (value / scale) * 100 + '%', background: index ? '#8a968b' : '#7c9d39' }} />
          </div>
        </div>
      ))}
      <div className="trial-delta">
        <strong>{Math.abs(improvement).toFixed(1)}%</strong>
        <span>{improvement >= 0 ? 'lower' : 'higher'} error than the baseline</span>
      </div>
    </section>
  )
}

export default function DetectorTrial() {
  const [day, setDay] = useState(dates[0])
  const [hour, setHour] = useState(9)
  const [visible, setVisible] = useState(['measured', 'forecast'])
  const rows = days[day]
  const selected = rows.reduce(
    (best, row, index) => (Math.abs(row.hour - hour) < Math.abs(rows[best].hour - hour) ? index : best),
    0,
  )
  const current = rows[selected]
  const select = (index) => setHour(rows[index].hour)
  return (
    <main className="shell trial-page">
      <div className="page-title">
        <div>
          <div className="trial-id">
            UTD19 <span>/</span> Detector {report.detector}
          </div>
          <h1>Torino speed forecast</h1>
          <p>
            Average road speed {report.horizonMinutes} minutes ahead, compared with detector measurements.
          </p>
        </div>
        <label className="trial-date">
          Validation date
          <span className="select-wrap">
            <Icon name="clock" size={15} />
            <select value={day} onChange={(e) => setDay(e.target.value)}>
              {dates.map((date) => (
                <option value={date} key={date}>
                  {showDate(date)}
                </option>
              ))}
            </select>
            <Icon name="chevron" size={14} />
          </span>
        </label>
      </div>
      <div className="trial-layout">
        <section className="trial-replay">
          <div className="replay-heading">
            <div>
              <h2>Speed profile</h2>
              <p>Hourly validation means · km/h</p>
            </div>
            <div className="trial-legend" aria-label="Visible series">
              {series.map((s) => (
                <button
                  key={s.key}
                  aria-pressed={visible.includes(s.key)}
                  disabled={visible.length === 1 && visible.includes(s.key)}
                  onClick={() =>
                    setVisible(
                      visible.includes(s.key) ? visible.filter((k) => k !== s.key) : [...visible, s.key],
                    )
                  }
                >
                  <i style={{ background: s.color }} />
                  {s.name}
                </button>
              ))}
            </div>
          </div>
          <SpeedChart rows={rows} selected={selected} select={select} visible={visible} />
          <div className="hour-picker">
            <label htmlFor="issue-hour">Forecast issue hour</label>
            <input
              id="issue-hour"
              type="range"
              min="0"
              max={rows.length - 1}
              value={selected}
              aria-valuetext={hourLabel(current.hour)}
              onChange={(e) => select(Number(e.target.value))}
            />
            <output htmlFor="issue-hour">{hourLabel(current.hour)}</output>
          </div>
          <div className="trial-readout" aria-live="polite">
            {[
              ['Measured speed', current.measured, 'km/h'],
              ['Forecast speed', current.forecast, 'km/h'],
              ['Mean input flow', current.flow, 'veh/h/lane'],
            ].map(([name, value, unit]) => (
              <div key={name}>
                <span>{name}</span>
                <strong>
                  {value.toFixed(unit === 'km/h' ? 1 : 0)} <small>{unit}</small>
                </strong>
              </div>
            ))}
          </div>
        </section>
        <aside className="trial-sidebar">
          <Accuracy />
          <section className="panel trial-coverage">
            <div className="panel-title">
              <Icon name="layers" />
              <h2>Trial coverage</h2>
            </div>
            <p>
              {report.usableDateCount} usable dates · {showDate(report.firstForecast)} –{' '}
              {showDate(report.lastForecast)}
            </p>
            <div className="split-bar" aria-hidden="true">
              {Object.entries(report.partitionRows).map(([key, count]) => (
                <i key={key} className={key} style={{ flex: count }} />
              ))}
            </div>
            <dl>
              {Object.entries({ train: 'Training', validation: 'Validation', test: 'Test · held out' }).map(
                ([key, label]) => (
                  <div key={key}>
                    <dt>
                      <i className={key} />
                      {label}
                    </dt>
                    <dd>{report.partitionRows[key].toLocaleString('en-GB')}</dd>
                  </div>
                ),
              )}
            </dl>
          </section>
        </aside>
      </div>
      <details className="panel trial-table">
        <summary>
          Hourly validation data <span>{showDate(day)}</span>
          <Icon name="chevron" size={16} />
        </summary>
        <div className="trial-scroll">
          <table>
            <caption className="sr-only">Validation aggregates grouped by local forecast issue hour</caption>
            <thead>
              <tr>
                {[
                  'Issue hour',
                  'Forecasts',
                  'Measured (km/h)',
                  'Forecast (km/h)',
                  'Baseline (km/h)',
                  'MAE (km/h)',
                ].map((t) => (
                  <th scope="col" key={t}>
                    {t}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {rows.map((row) => (
                <tr key={row.hour}>
                  <th scope="row">{hourLabel(row.hour)}</th>
                  <td>{row.count}</td>
                  {[row.measured, row.forecast, row.baseline, row.mae].map((v, i) => (
                    <td key={i}>{v.toFixed(2)}</td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </details>
    </main>
  )
}
