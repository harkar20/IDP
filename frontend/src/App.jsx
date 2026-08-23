import { useState } from 'react'
import './App.css'
import 'leaflet/dist/leaflet.css'
import { MapContainer, TileLayer, Marker, Popup } from 'react-leaflet'

function App() {
  const [area, setArea] = useState('')
  const [road, setRoad] = useState('')
  const [weather, setWeather] = useState('')
  const [incidents, setIncidents] = useState(0)
  const [prediction, setPrediction] = useState(null)

  const roadsByArea = {
    "Indiranagar": ["100 Feet Road", "CMH Road"],
    "Koramangala": ["Sony World Junction", "Sarjapur Road"],
    "Whitefield": ["Marathahalli Bridge", "ITPL Main Road"],
    "M.G. Road": ["Trinity Circle", "Anil Kumble Circle"],
    "Hebbal": ["Ballari Road", "Hebbal Flyover"],
    "Jayanagar": ["Jayanagar 4th Block", "South End Circle"],
    "Yeshwanthpur": ["Yeshwanthpur Circle", "Tumkur Road"],
    "Electronic City": ["Silk Board Junction", "Hosur Road"]
  }

  const areas = Object.keys(roadsByArea)

  const getPrediction = async () => {
    const response = await fetch('http://127.0.0.1:8000/predict-congestion', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        area: area,
        road: road,
        weather: weather,
        incidents: incidents
      })
    })
    const data = await response.json()
    setPrediction(data.predicted_congestion_level)
  }

  const getResultStyle = (level) => {
    if (level >= 80) return { backgroundColor: '#fee2e2', color: '#b91c1c' }  // red - high congestion
    if (level >= 50) return { backgroundColor: '#fef9c3', color: '#a16207' }  // yellow - medium
    return { backgroundColor: '#dcfce7', color: '#15803d' }  // green - low congestion
  }

  return (
    <>
      <div className="app-container">
        <h1>STIP — Traffic Prediction</h1>

        <div className="form-group">
          <label>Area</label>
          <select value={area} onChange={(e) => { setArea(e.target.value); setRoad('') }}>
            <option value="">-- Select Area --</option>
            {areas.map((a) => (
              <option key={a} value={a}>{a}</option>
            ))}
          </select>
        </div>

        <div className="form-group">
          <label>Road</label>
          <select value={road} onChange={(e) => setRoad(e.target.value)} disabled={!area}>
            <option value="">-- Select Road --</option>
            {area && roadsByArea[area].map((r) => (
              <option key={r} value={r}>{r}</option>
            ))}
          </select>
        </div>

        <div className="form-group">
          <label>Weather</label>
          <select value={weather} onChange={(e) => setWeather(e.target.value)}>
            <option value="">-- Select Weather --</option>
            <option value="Clear">Clear</option>
            <option value="Overcast">Overcast</option>
            <option value="Fog">Fog</option>
            <option value="Rain">Rain</option>
            <option value="Windy">Windy</option>
          </select>
        </div>

        <div className="form-group">
          <label>Incident Reports</label>
          <input 
            type="number" 
            min="0" 
            value={incidents} 
            onChange={(e) => setIncidents(Number(e.target.value))} 
          />
        </div>

        <button onClick={getPrediction} disabled={!area || !road || !weather}>
          Get Prediction
        </button>

        {prediction !== null && (
          <div className="result" style={getResultStyle(prediction)}>
            Predicted Congestion Level: <strong>{prediction}</strong>
          </div>
        )}
      </div>

      <div style={{ maxWidth: '900px', margin: '30px auto' }}>
        <h2 style={{ textAlign: 'center' }}>Live Traffic Map</h2>
        <MapContainer 
          center={[12.9716, 77.5946]} 
          zoom={12} 
          style={{ height: '500px', width: '100%', borderRadius: '12px' }}
        >
          <TileLayer
            url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
            attribution='&copy; OpenStreetMap contributors'
          />
        </MapContainer>
      </div>
    </>
  )
}

export default App