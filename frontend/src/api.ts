export const base = '/api/v1'
export class ApiError extends Error {
  constructor(
    public status: number,
    message: string,
  ) {
    super(message)
  }
}
export async function api<T>(path: string, method = 'GET', body?: unknown): Promise<T> {
  const binary = body instanceof Blob
  const response = await fetch(base + path, {
    method,
    credentials: 'same-origin',
    cache: 'no-store',
    headers:
      body == null ? undefined : { 'Content-Type': binary ? 'audio/wav' : 'application/json' },
    body: body == null ? undefined : binary ? body : JSON.stringify(body),
  })
  if (!response.ok) {
    const problem = await response.json().catch(() => ({}))
    const message =
      typeof problem.detail === 'string'
        ? problem.detail
        : 'Request failed (' + response.status + ')'
    throw new ApiError(response.status, message)
  }
  return response.status === 204 ? (undefined as T) : response.json()
}
