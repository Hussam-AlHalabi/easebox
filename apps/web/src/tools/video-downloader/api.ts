import { requestJson } from '../../lib/http.ts';

import type { JobView, MediaInfo, MediaKind } from './types.ts';

const BASE = '/api/v1/media';

export function inspectMedia(url: string, signal?: AbortSignal): Promise<MediaInfo> {
  return requestJson<MediaInfo>(`${BASE}/inspect`, {
    method: 'POST',
    body: { url },
    ...(signal ? { signal } : {}),
  });
}

export function createJob(
  request: { url: string; kind: MediaKind; quality: string },
  signal?: AbortSignal,
): Promise<JobView> {
  return requestJson<JobView>(`${BASE}/jobs`, {
    method: 'POST',
    body: request,
    ...(signal ? { signal } : {}),
  });
}

export function getJob(id: string, signal?: AbortSignal): Promise<JobView> {
  return requestJson<JobView>(`${BASE}/jobs/${encodeURIComponent(id)}`, signal ? { signal } : {});
}

export function cancelJob(id: string): Promise<void> {
  return requestJson<undefined>(`${BASE}/jobs/${encodeURIComponent(id)}`, { method: 'DELETE' });
}
