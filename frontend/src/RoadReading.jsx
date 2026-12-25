import { useEffect, useState } from 'react'
import { latestReading } from './traffic.js'

const utcFormat = new Intl.DateTimeFormat('en-GB', {
  day: 'numeric', month: 'short', year: 'numeric', hour: '2-digit', minute: '2-digit',
  timeZone: 'UTC', timeZoneName: 'short',
})

export default function RoadReading({ road }) {
  const [attempt, setAttempt] = useState(0)
  const [state, setState] = useState({ status: road ? 'loading' : 'idle' })
  useEffect(() => {
    if (!road) return
    const controller = new AbortController()
    latestReading(road, controller.signal).then(row => {
      if (!controller.signal.aborted) setState(row ? { status: 'ready', row } : { status: 'empty' })
    }).catch(error => {
      if (!controller.signal.aborted) setState({ status: 'error', message: error.message })
    })
    return () => controller.abort()
  }, [road, attempt])

  const { row } = state
  function refresh() {
    setState({ status: 'loading' })
    setAttempt(value => value + 1)
  }
  return (
    <section className="panel data-panel" aria-labelledby="reading-title">
      <div className="data-heading"><h3 id="reading-title">Latest traffic reading</h3>
        {road && <button type="button" className="text-button" disabled={state.status === 'loading'} onClick={refresh}>
          {state.status === 'error' ? 'Retry readings' : 'Refresh'}
        </button>}
      </div>
      <div role="status" aria-atomic="true">
        {state.status === 'idle' && <><p className="state-label">Choose a road</p><p className="muted">The latest completed five-minute reading will appear here.</p></>}
        {state.status === 'loading' && <p className="state-label">Loading reading for {road}…</p>}
        {state.status === 'empty' && <><p className="state-label">No readings yet</p><p className="muted">No completed windows were returned for {road}.</p></>}
        {state.status === 'error' && <><p className="state-label">Reading unavailable</p><p className="muted">{state.message}</p></>}
        {row && <>
          <p className="reading-location">{row.roadId} <span className="source">{row.source === 'measured' ? 'Measured' : 'Simulated'}</span></p>
          <dl className="measurements">
            <div><dt>Vehicles in 5 min</dt><dd>{row.count}</dd></div>
            <div><dt>Monitored lanes</dt><dd>{row.observedLanes}</dd></div>
            <div><dt>Observed speed</dt><dd>{row.speedKmh == null ? 'Unavailable' : row.speedKmh + ' km/h'}</dd></div>
          </dl>
          <p className="muted">Window ended <time dateTime={row.windowEnd}>{utcFormat.format(new Date(row.windowEnd))}</time> · {row.deviceId}</p>
        </>}
      </div>
    </section>
  )
}
