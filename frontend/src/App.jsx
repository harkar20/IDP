import { useState } from 'react'

function App() {
  const [prediction, setPrediction] = useState(null)

  const testBackend = async () => {
    const response = await fetch('http://127.0.0.1:8000/predict-congestion', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        area: 'Koramangala',
        road: 'Sony World Junction',
        weather: 'Rain',
        incidents: 1
      })
    })
    const data = await response.json()
    setPrediction(data.predicted_congestion_level)
  }

  return (
    <div style={{ padding: '40px', fontFamily: 'sans-serif' }}>
      <h1>STIP — Traffic Prediction Test</h1>
      <button onClick={testBackend}>Get Prediction</button>
      {prediction !== null && (
        <p>Predicted Congestion Level: <strong>{prediction}</strong></p>
      )}
    </div>
  )
}

export default App