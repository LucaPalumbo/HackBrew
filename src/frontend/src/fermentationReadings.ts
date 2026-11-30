import type { Reading } from './readings'

export async function loadFermentationExportCutoff(
  identifier: string,
  signal: AbortSignal,
): Promise<number | null> {
  const response = await fetch(
    `/api/fermentations/${encodeURIComponent(identifier)}`,
    { cache: 'no-store', signal },
  )
  if (!response.ok) throw new Error('Fermentation unavailable')
  const payload: { latest_reading: Reading | null } = await response.json()
  return payload.latest_reading?.timestamp ?? null
}

export async function loadFermentationReadings(
  identifier: string,
  bounds: { from?: number; to: number },
  signal: AbortSignal,
): Promise<Reading[]> {
  const pages: Reading[][] = []
  const period = new URLSearchParams({
    limit: '200',
    to_timestamp: String(bounds.to),
  })
  if (bounds.from !== undefined)
    period.set('from_timestamp', String(bounds.from))
  let cursor: string | null
  do {
    const response = await fetch(
      `/api/fermentations/${encodeURIComponent(identifier)}/readings?${period}`,
      { cache: 'no-store', signal },
    )
    if (!response.ok) throw new Error('Readings unavailable')
    const page: { readings: Reading[]; next_before: string | null } =
      await response.json()
    pages.push(page.readings)
    cursor = page.next_before
    if (cursor) period.set('before', cursor)
  } while (cursor)
  return pages.reverse().flat()
}
