export async function analyze(birth) {
  const response = await fetch('/api/v1/analyses', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(birth),
    cache: 'no-store',
    signal: AbortSignal.timeout(12000),
  })
  if (!response.headers.get('content-type')?.includes('application/json')) {
    throw new Error('서비스에 연결할 수 없습니다. 잠시 후 다시 시도해 주세요.')
  }
  const data = await response.json()
  if (!response.ok || !data.chart) {
    throw new Error(data.message || '결과를 받아오지 못했습니다.')
  }
  return data.chart
}
