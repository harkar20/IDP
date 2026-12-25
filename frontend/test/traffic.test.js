import assert from 'node:assert/strict'
import test from 'node:test'
import { latestReading } from '../src/traffic.js'

const signal = () => new AbortController().signal

test('distinguishes empty history, a zero reading, the wrong road and a failed lookup', async t => {
  const road = 'Sample Road'
  const fetch = t.mock.method(globalThis, 'fetch', () => Response.json([]))
  assert.equal(await latestReading(road, signal()), null)
  assert.ok(fetch.mock.calls[0].arguments[0].endsWith('/roads/Sample%20Road/readings?limit=1'))
  const reading = { roadId: road, deviceId: 'test', windowEnd: '2024-01-02T09:05:00Z',
    windowSeconds: 300, count: 0, observedLanes: 2, source: 'simulated', speedKmh: null }
  fetch.mock.mockImplementation(() => Response.json([reading]))
  assert.deepEqual(await latestReading(road, signal()), reading)
  await assert.rejects(latestReading('Other Road', signal()), /invalid reading/)
  fetch.mock.mockImplementation(() => new Response(null, { status: 503 }))
  await assert.rejects(latestReading(road, signal()), /503/)
})
