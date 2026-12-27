/** Shapes returned by the video downloader API. Keep in sync with the server schemas. */

export type MediaKind = 'video' | 'audio';

export type JobStatus = 'queued' | 'downloading' | 'processing' | 'ready' | 'failed' | 'cancelled';

export interface PlatformInfo {
  id: string;
  name: string;
}

export interface QualityOption {
  id: string;
  label: string;
  approxBytes: number | null;
}

export interface MediaInfo {
  url: string;
  platform: PlatformInfo;
  title: string;
  uploader: string | null;
  durationSeconds: number | null;
  thumbnailUrl: string | null;
  videoOptions: QualityOption[];
  audioOptions: QualityOption[];
}

export interface JobView {
  id: string;
  status: JobStatus;
  kind: MediaKind;
  progress: number;
  fileName: string | null;
  fileSize: number | null;
  downloadUrl: string | null;
  expiresInSeconds: number | null;
  error: { code: string; message: string } | null;
}
