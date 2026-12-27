/** A failed API call, with a message that is safe to show on screen. */
export class ApiError extends Error {
  readonly code: string;
  readonly status: number;

  constructor(code: string, message: string, status: number) {
    super(message);
    this.name = 'ApiError';
    this.code = code;
    this.status = status;
  }
}

interface ErrorBody {
  error?: { code?: unknown; message?: unknown };
}

function isAbort(error: unknown): boolean {
  return error instanceof DOMException && error.name === 'AbortError';
}

/**
 * Call the JSON API.
 *
 * Every failure, including being offline, is thrown as an `ApiError`.
 * Aborted requests re-throw the original `AbortError` so callers can ignore them.
 */
export async function requestJson<T>(
  path: string,
  options: { method?: 'GET' | 'POST' | 'DELETE'; body?: unknown; signal?: AbortSignal } = {},
): Promise<T> {
  const headers: Record<string, string> = { Accept: 'application/json' };
  const init: RequestInit = { method: options.method ?? 'GET', headers };
  if (options.signal) {
    init.signal = options.signal;
  }
  if (options.body !== undefined) {
    headers['Content-Type'] = 'application/json';
    init.body = JSON.stringify(options.body);
  }

  let response: Response;
  try {
    response = await fetch(path, init);
  } catch (error) {
    if (isAbort(error)) {
      throw error;
    }
    throw new ApiError(
      'network',
      "Can't reach the service. Check your connection and try again.",
      0,
    );
  }

  if (response.status === 204) {
    return undefined as T;
  }

  let payload: unknown = null;
  try {
    payload = await response.json();
  } catch {
    // Fall through: a non-JSON body is handled below.
  }

  if (!response.ok) {
    const details = (payload as ErrorBody | null)?.error;
    const code = typeof details?.code === 'string' ? details.code : `http_${response.status}`;
    const message =
      typeof details?.message === 'string' ? details.message : 'Something went wrong. Try again.';
    throw new ApiError(code, message, response.status);
  }
  return payload as T;
}

export { isAbort };
