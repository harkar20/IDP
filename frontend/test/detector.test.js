import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import test from 'node:test'

test('hourly replay covers the saved validation split and reproduces its forecast error', () => {
  const file = new URL('../src/data/torino-validation.json', import.meta.url)
  const { report, days } = JSON.parse(readFileSync(file, 'utf8'))
  let count = 0
  let absoluteError = 0
  for (const [date, hours] of Object.entries(days)) {
    assert.ok(date >= report.validationFrom.slice(0, 10) && date < report.testFrom.slice(0, 10))
    let previous = -1
    for (const row of hours) {
      assert.ok(Number.isInteger(row.hour) && row.hour > previous && row.hour < 24)
      assert.ok(Number.isInteger(row.count) && row.count > 0 && row.count <= 3600 / report.intervalSeconds)
      for (const key of ['measured', 'forecast', 'baseline', 'mae', 'flow']) {
        assert.ok(Number.isFinite(row[key]) && row[key] >= 0)
      }
      previous = row.hour
      count += row.count
      absoluteError += row.count * row.mae
    }
  }
  assert.equal(count, report.partitionRows.validation)
  // The export rounds hourly averages to three decimal places.
  assert.ok(Math.abs(absoluteError / count - report.scores.validation.maeKmh) <= 0.0005)
})
