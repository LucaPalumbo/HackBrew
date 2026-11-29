import type { Reading } from './readings'

export type MeasurementKey =
  | 'temperature'
  | 'specific_gravity'
  | 'battery'
  | 'gravity_velocity'
  | 'accel_x'
  | 'accel_y'
  | 'accel_z'
export type MeasurementScale =
  'temperature' | 'density' | 'battery' | 'velocity' | 'acceleration'
export type Measurement = {
  key: MeasurementKey
  label: string
  unit: string
  scale: MeasurementScale
}

export const measurements: Measurement[] = [
  {
    key: 'temperature',
    label: 'Temperatura °C',
    unit: '°C',
    scale: 'temperature',
  },
  {
    key: 'specific_gravity',
    label: 'Densità SG',
    unit: 'SG',
    scale: 'density',
  },
  {
    key: 'battery',
    label: 'Batteria %',
    unit: '%',
    scale: 'battery',
  },
  {
    key: 'gravity_velocity',
    label: 'Velocità densità · punti SG/giorno',
    unit: 'punti SG/giorno',
    scale: 'velocity',
  },
  {
    key: 'accel_x',
    label: 'Accelerazione X · unità non specificata',
    unit: 'unità non specificata',
    scale: 'acceleration',
  },
  {
    key: 'accel_y',
    label: 'Accelerazione Y · unità non specificata',
    unit: 'unità non specificata',
    scale: 'acceleration',
  },
  {
    key: 'accel_z',
    label: 'Accelerazione Z · unità non specificata',
    unit: 'unità non specificata',
    scale: 'acceleration',
  },
]

export function measurementValue(
  reading: Reading,
  key: MeasurementKey,
): number | null {
  return key === 'gravity_velocity' && reading.valid === false
    ? null
    : reading[key]
}

export function formatMeasurement(value: number, key: MeasurementKey): string {
  const text = String(value)
  if (key === 'specific_gravity' && !text.includes('e')) {
    const [whole, fraction = ''] = text.split('.')
    return `${whole}.${fraction.padEnd(3, '0')}`
  }
  if (key === 'temperature' && !text.includes('.') && !text.includes('e'))
    return `${text},0`
  return text.replace('.', ',')
}

export function exactMeasurement(
  reading: Reading,
  key: MeasurementKey,
): string {
  const value = measurementValue(reading, key)
  if (value === null)
    return key === 'gravity_velocity' && reading.valid === false
      ? 'Non disponibile (velocità non valida)'
      : 'Non disponibile'
  return formatMeasurement(value, key)
}
