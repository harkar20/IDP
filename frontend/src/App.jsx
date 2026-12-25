import { useEffect, useState } from 'react'
import RoadReading from './RoadReading.jsx'
import DetectorTrial from './DetectorTrial.jsx'
import { BrandMark, Icon } from './Icons.jsx'
import './App.css'

const tabs = [
  { key: 'trial', label: 'Detector trial', icon: 'pulse' },
  { key: 'roads', label: 'Road readings', icon: 'road' },
]

function currentPage() {
  const hash = window.location.hash.slice(1)
  if (hash === 'observations') return 'roads'
  return tabs.some((tab) => tab.key === hash) ? hash : 'trial'
}

function Header({ page }) {
  return (
    <header className="topbar">
      <div className="shell masthead">
        <a className="brand" href="#trial" aria-label="STIP detector trial">
          <BrandMark />
          <span>
            <strong>STIP</strong>
            <small>Traffic intelligence</small>
          </span>
        </a>
        <nav aria-label="Main navigation">
          {tabs.map((tab) => (
            <a key={tab.key} href={'#' + tab.key} aria-current={page === tab.key ? 'page' : undefined}>
              <Icon name={tab.icon} size={16} />
              {tab.label}
            </a>
          ))}
        </nav>
        <div className="region">
          <span className="region-icon">
            <Icon name="pin" size={16} />
          </span>
          Torino
          <span className="region-code">IT</span>
        </div>
      </div>
    </header>
  )
}

function RoadReadingsPage() {
  const [input, setInput] = useState('')
  const [road, setRoad] = useState('')

  function handleSubmit(event) {
    event.preventDefault()
    setRoad(input.trim())
  }

  return (
    <main className="shell">
      <div className="page-title">
        <div>
          <h1>Road readings</h1>
          <p>Inspect the latest recorded five-minute sensor window for a road ID.</p>
        </div>
      </div>
      <section className="panel directory">
        <form className="directory-head" onSubmit={handleSubmit}>
          <div className="panel-title">
            <Icon name="road" />
            <h2>Lookup road</h2>
          </div>
          <div className="directory-tools">
            <label className="search-control">
              <Icon name="search" size={15} />
              <input
                aria-label="Road ID"
                value={input}
                onChange={(e) => setInput(e.target.value)}
                placeholder="Enter road ID (e.g. Sample Road)"
              />
            </label>
            <button type="submit" className="primary">
              Look up
            </button>
          </div>
        </form>
      </section>
      <div style={{ marginTop: 20 }}>
        <RoadReading key={road} road={road} />
      </div>
    </main>
  )
}

export default function App() {
  const [page, setPage] = useState(currentPage)

  useEffect(() => {
    function navigate() {
      setPage(currentPage())
      window.scrollTo(0, 0)
    }
    window.addEventListener('hashchange', navigate)
    return () => window.removeEventListener('hashchange', navigate)
  }, [])

  useEffect(() => {
    document.title = (tabs.find((t) => t.key === page)?.label ?? 'Detector trial') + ' · STIP Traffic Intelligence'
  }, [page])

  return (
    <>
      <a
        className="skip-link"
        href="#main-content"
        onClick={(e) => {
          e.preventDefault()
          document.getElementById('main-content')?.focus()
        }}
      >
        Skip to content
      </a>
      <Header page={page} />
      <div id="main-content" tabIndex="-1">
        {page === 'roads' ? <RoadReadingsPage /> : <DetectorTrial />}
      </div>
      <footer className="site-footer shell">
        <span>
          STIP <b>/</b> Torino local time
        </span>
        <span>
          <a href="https://utd19.ethz.ch/" target="_blank" rel="noreferrer">
            UTD19 · ETH Zürich
          </a>
        </span>
      </footer>
    </>
  )
}
