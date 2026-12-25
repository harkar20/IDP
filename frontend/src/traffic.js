const apiBase = (import.meta.env?.VITE_API_BASE_URL ?? '/traffic-api').replace(/\/+$/, '')

async function request(path, options) {
  let response
  try {
    response = await fetch(apiBase + path, {
      ...options,
      signal: AbortSignal.any([options.signal, AbortSignal.timeout(15000)]),
    })
  } catch (error) {
    if (options.signal.aborted) throw error
    if (error.name === 'TimeoutError') throw new Error('The traffic API took too long to respond.')
    throw new Error('Could not reach the traffic API. Check the connection and try again.')
  }
  if (!response.ok) {
    if (response.status === 422) throw new Error('The API could not accept this request. Check the road ID and retry.')
    throw new Error('The traffic API returned an error (HTTP ' + response.status + '). Please retry.')
  }
  try {
    return await response.json()
  } catch {
    throw new Error('The traffic API returned an incomplete or unreadable response. Please retry.')
  }
}

export async function latestReading(road, signal) {
  const data = await request('/roads/' + encodeURIComponent(road) + '/readings?limit=1', { signal })
  if (!Array.isArray(data)) throw new Error('The API returned an unreadable road history.')
  if (!data.length) return null
  const row = data[0]
  if (row?.roadId !== road || typeof row.deviceId !== 'string' ||
      !['measured', 'simulated'].includes(row.source) ||
      !Number.isSafeInteger(row.count) || row.count < 0 ||
      !Number.isSafeInteger(row.observedLanes) || row.observedLanes < 1 ||
      row.windowSeconds !== 300 || !Number.isFinite(Date.parse(row.windowEnd)) ||
      (row.speedKmh != null && (!Number.isFinite(row.speedKmh) || row.speedKmh < 0))) {
    throw new Error('The API returned an invalid reading for this road.')
  }
  return row
}
