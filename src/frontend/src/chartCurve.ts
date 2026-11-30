import type { Reading } from './readings'
import { measurementValue } from './measurements'
import type { Measurement } from './measurements'

export type CurvePoint = {
  x: number
  y: number
  reading?: Reading
  context: boolean
}

export function curvePoints(
  readings: Reading[],
  metric: Measurement,
): CurvePoint[] {
  return readings.flatMap((reading) => {
    const y = measurementValue(reading, metric.key)
    return y == null
      ? []
      : [{ reading, x: reading.timestamp * 1000, y, context: false }]
  })
}

export function clipCurve(
  points: CurvePoint[],
  range: [number, number],
): CurvePoint[] {
  const first = range[0] * 1000,
    last = range[1] * 1000
  const clipped: CurvePoint[] = []
  const edge = (a: CurvePoint, b: CurvePoint, x: number): CurvePoint => {
    const fraction = (x - a.x) / (b.x - a.x)
    // These are drawing vertices, never Reading objects or tooltip candidates.
    return { x, y: a.y * (1 - fraction) + b.y * fraction, context: true }
  }
  let low = 0
  let high = points.length
  while (low < high) {
    const middle = (low + high) >>> 1
    if (points[middle]!.x < first) low = middle + 1
    else high = middle
  }
  for (let index = low; index < points.length; index++) {
    const point = points[index]!,
      previous = points[index - 1]
    if (previous && previous.x < first && point.x > first)
      clipped.push(edge(previous, point, first))
    if (point.x >= first && point.x <= last) clipped.push(point)
    if (point.x > last) {
      if (previous && previous.x < last)
        clipped.push(edge(previous, point, last))
      break
    }
  }
  return clipped
}
