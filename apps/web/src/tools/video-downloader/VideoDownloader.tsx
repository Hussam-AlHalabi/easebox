import { useCallback, useEffect, useEffectEvent, useId, useReducer, useRef, useState } from 'react';
import { useSearchParams } from 'react-router';

import { isIos } from '../../lib/device.ts';
import { formatBytes, formatDuration } from '../../lib/format.ts';
import { ApiError, isAbort } from '../../lib/http.ts';
import { readStored, writeStored } from '../../lib/storage.ts';

import { cancelJob, createJob, getJob, inspectMedia } from './api.ts';
import { detectPlatformName, sharedLinkFrom } from './platforms.ts';
import { ShareHelp } from './ShareHelp.tsx';
import type { JobView, MediaInfo, MediaKind, QualityOption } from './types.ts';

const POLL_INTERVAL_MS = 1000;
const KIND_KEY = 'video-downloader.kind';
const SUPPORTED = 'Instagram, TikTok, YouTube, Facebook, LinkedIn, Snapchat, X, and many more';

type Phase =
  | { name: 'idle' }
  | { name: 'inspecting' }
  | { name: 'choosing'; media: MediaInfo }
  | { name: 'working'; media: MediaInfo; job: JobView }
  | { name: 'ready'; media: MediaInfo; job: JobView };

interface State {
  phase: Phase;
  error: string | null;
}

type Action =
  | { type: 'inspect' }
  | { type: 'inspected'; media: MediaInfo }
  | { type: 'job'; job: JobView }
  | { type: 'backToChoices'; error?: string }
  | { type: 'failed'; error: string }
  | { type: 'reset' };

const initialState: State = { phase: { name: 'idle' }, error: null };

function reducer(state: State, action: Action): State {
  switch (action.type) {
    case 'inspect':
      return { phase: { name: 'inspecting' }, error: null };
    case 'inspected':
      return { phase: { name: 'choosing', media: action.media }, error: null };
    case 'job': {
      if (!('media' in state.phase)) {
        return state;
      }
      const { media } = state.phase;
      const { job } = action;
      if (job.status === 'ready') {
        return { phase: { name: 'ready', media, job }, error: null };
      }
      if (job.status === 'failed') {
        const error = job.error?.message ?? 'The download failed. Try again.';
        return { phase: { name: 'choosing', media }, error };
      }
      if (job.status === 'cancelled') {
        return { phase: { name: 'choosing', media }, error: null };
      }
      return { phase: { name: 'working', media, job }, error: null };
    }
    case 'backToChoices':
      return 'media' in state.phase
        ? { phase: { name: 'choosing', media: state.phase.media }, error: action.error ?? null }
        : state;
    case 'failed':
      return { phase: { name: 'idle' }, error: action.error };
    case 'reset':
      return initialState;
  }
}

function messageOf(error: unknown): string {
  return error instanceof ApiError ? error.message : 'Something went wrong. Try again.';
}

function workingLabel(job: JobView): string {
  if (job.status === 'queued') {
    return 'Waiting for a free slot';
  }
  if (job.status === 'processing') {
    return job.kind === 'audio' ? 'Converting to MP3' : 'Putting the file together';
  }
  return `Downloading ${Math.round(job.progress * 100)}%`;
}

export default function VideoDownloader() {
  const [searchParams, setSearchParams] = useSearchParams();
  // A link shared from another app (Android share sheet, iOS Shortcut) arrives
  // in the address. Read it once, when the page opens.
  const [sharedLink] = useState(() => sharedLinkFrom(searchParams));
  const [state, dispatch] = useReducer(reducer, sharedLink, (shared): State =>
    shared ? { phase: { name: 'inspecting' }, error: null } : initialState,
  );
  const [link, setLink] = useState(sharedLink ?? '');
  const [kind, setKind] = useState<MediaKind>(() =>
    readStored(KIND_KEY) === 'audio' ? 'audio' : 'video',
  );
  const [quality, setQuality] = useState('best');
  const inspectAbort = useRef<AbortController | null>(null);
  const inputId = useId();
  const { phase } = state;

  const abortInspect = useCallback(() => {
    inspectAbort.current?.abort();
  }, []);

  const runInspect = useCallback(async (value: string) => {
    inspectAbort.current?.abort();
    const controller = new AbortController();
    inspectAbort.current = controller;
    try {
      const media = await inspectMedia(value, controller.signal);
      dispatch({ type: 'inspected', media });
    } catch (error) {
      if (!isAbort(error)) {
        dispatch({ type: 'failed', error: messageOf(error) });
      }
    }
  }, []);

  const inspect = (value: string) => {
    const trimmed = value.trim();
    if (trimmed) {
      dispatch({ type: 'inspect' });
      void runInspect(trimmed);
    }
  };

  // Start right away for a shared link, and clean the address so that a
  // reload does not start again.
  const startShared = useEffectEvent((shared: string) => {
    setSearchParams({}, { replace: true });
    void runInspect(shared);
  });
  useEffect(() => {
    if (sharedLink) {
      startShared(sharedLink);
    }
    return abortInspect;
  }, [sharedLink, abortInspect]);

  // Poll the job while the server prepares the file.
  const workingJobId = phase.name === 'working' ? phase.job.id : null;
  useEffect(() => {
    if (!workingJobId) {
      return;
    }
    const controller = new AbortController();
    let timer: number | undefined;

    const poll = async () => {
      try {
        const job = await getJob(workingJobId, controller.signal);
        dispatch({ type: 'job', job });
        if (
          job.status === 'queued' ||
          job.status === 'downloading' ||
          job.status === 'processing'
        ) {
          timer = window.setTimeout(() => void poll(), POLL_INTERVAL_MS);
        }
      } catch (error) {
        if (!isAbort(error)) {
          dispatch({ type: 'backToChoices', error: messageOf(error) });
        }
      }
    };
    timer = window.setTimeout(() => void poll(), POLL_INTERVAL_MS);

    return () => {
      controller.abort();
      window.clearTimeout(timer);
    };
  }, [workingJobId]);

  const media = 'media' in phase ? phase.media : null;
  const availableKinds: MediaKind[] = [];
  if (media && media.videoOptions.length > 0) availableKinds.push('video');
  if (media && media.audioOptions.length > 0) availableKinds.push('audio');

  // The remembered choice may not exist for this video, so fall back to the
  // first format and quality that do.
  const activeKind = availableKinds.includes(kind) ? kind : (availableKinds[0] ?? 'video');
  const options: QualityOption[] = media
    ? activeKind === 'video'
      ? media.videoOptions
      : media.audioOptions
    : [];
  const activeQuality = options.some((option) => option.id === quality)
    ? quality
    : (options[0]?.id ?? 'best');

  const chooseKind = (next: MediaKind) => {
    setKind(next);
    writeStored(KIND_KEY, next);
  };

  const startDownload = async () => {
    if (phase.name !== 'choosing') {
      return;
    }
    try {
      const job = await createJob({
        url: phase.media.url,
        kind: activeKind,
        quality: activeQuality,
      });
      dispatch({ type: 'job', job });
    } catch (error) {
      dispatch({ type: 'backToChoices', error: messageOf(error) });
    }
  };

  const cancel = () => {
    if (phase.name === 'working') {
      void cancelJob(phase.job.id).catch(() => undefined);
      dispatch({ type: 'backToChoices' });
    }
  };

  const startOver = () => {
    if (phase.name === 'ready') {
      // Delete the prepared file now instead of waiting for it to expire.
      void cancelJob(phase.job.id).catch(() => undefined);
    }
    setLink('');
    dispatch({ type: 'reset' });
  };

  const paste = async () => {
    try {
      const text = await navigator.clipboard.readText();
      if (text.trim()) {
        setLink(text.trim());
        inspect(text);
      }
    } catch {
      // Clipboard access was refused. The person can still paste by hand.
    }
  };

  const detected = detectPlatformName(link);
  const busy = phase.name === 'inspecting';

  return (
    <div className="downloader">
      <form
        className="link-form"
        onSubmit={(event) => {
          event.preventDefault();
          inspect(link);
        }}
      >
        <label className="field-label" htmlFor={inputId}>
          Video link
        </label>
        <div className="link-form__row">
          <input
            id={inputId}
            className="text-input"
            type="text"
            inputMode="url"
            autoComplete="off"
            autoCapitalize="none"
            autoCorrect="off"
            spellCheck={false}
            placeholder="https://"
            value={link}
            onChange={(event) => {
              setLink(event.target.value);
            }}
          />
          <button type="button" className="button button--quiet" onClick={() => void paste()}>
            Paste
          </button>
        </div>
        <p className="hint" aria-live="polite">
          {detected ? `${detected} link` : `Works with ${SUPPORTED}.`}
        </p>
        <button type="submit" className="button button--primary" disabled={busy || !link.trim()}>
          {busy ? 'Finding video' : 'Find video'}
        </button>
      </form>

      {state.error ? (
        <p className="notice notice--error" role="alert">
          {state.error}
        </p>
      ) : null}

      {media ? (
        <section className="result" aria-label="Video found">
          <MediaSummary media={media} />

          {phase.name === 'choosing' ? (
            <>
              {availableKinds.length > 1 ? (
                <div className="segmented" role="radiogroup" aria-label="Format">
                  {availableKinds.map((value) => (
                    <label key={value} className="segmented__item">
                      <input
                        type="radio"
                        name="kind"
                        value={value}
                        checked={activeKind === value}
                        onChange={() => {
                          chooseKind(value);
                        }}
                      />
                      <span>{value === 'video' ? 'Video' : 'Audio (MP3)'}</span>
                    </label>
                  ))}
                </div>
              ) : null}

              <fieldset className="choices">
                <legend className="field-label">Quality</legend>
                {options.map((option) => (
                  <label key={option.id} className="choice">
                    <input
                      type="radio"
                      name="quality"
                      value={option.id}
                      checked={activeQuality === option.id}
                      onChange={() => {
                        setQuality(option.id);
                      }}
                    />
                    <span className="choice__label">{option.label}</span>
                    {option.approxBytes ? (
                      <span className="choice__meta">about {formatBytes(option.approxBytes)}</span>
                    ) : null}
                  </label>
                ))}
              </fieldset>
              {activeKind === 'video' && options.length > 1 ? (
                <p className="hint">
                  Original keeps the best picture. If it won&apos;t play on an older phone, pick a
                  lower quality.
                </p>
              ) : null}

              <button
                type="button"
                className="button button--primary"
                onClick={() => void startDownload()}
              >
                {activeKind === 'video' ? 'Download video' : 'Download MP3'}
              </button>
            </>
          ) : null}

          {phase.name === 'working' ? (
            <div className="progress" role="status" aria-live="polite">
              <p className="progress__label">{workingLabel(phase.job)}</p>
              {phase.job.status === 'downloading' ? (
                <progress className="progress__bar" max={1} value={phase.job.progress} />
              ) : (
                <progress className="progress__bar" />
              )}
              <button type="button" className="button button--quiet" onClick={cancel}>
                Cancel
              </button>
            </div>
          ) : null}

          {phase.name === 'ready' ? <ReadyPanel job={phase.job} onStartOver={startOver} /> : null}
        </section>
      ) : null}

      <p className="fine-print">
        Only save videos you own or have permission to download. Private videos and paid content are
        not supported.
      </p>

      <ShareHelp />
    </div>
  );
}

function MediaSummary({ media }: { media: MediaInfo }) {
  const [thumbnailFailed, setThumbnailFailed] = useState(false);
  const details = [
    media.platform.name === 'Other' ? null : media.platform.name,
    media.uploader,
    media.durationSeconds ? formatDuration(media.durationSeconds) : null,
  ].filter((value): value is string => Boolean(value));

  return (
    <div className="media">
      {media.thumbnailUrl && !thumbnailFailed ? (
        <img
          className="media__thumb"
          src={media.thumbnailUrl}
          alt=""
          loading="lazy"
          decoding="async"
          referrerPolicy="no-referrer"
          onError={() => {
            setThumbnailFailed(true);
          }}
        />
      ) : null}
      <div className="media__text">
        <h2 className="media__title" dir="auto">
          {media.title}
        </h2>
        <p className="media__details">{details.join(', ')}</p>
      </div>
    </div>
  );
}

function ReadyPanel({ job, onStartOver }: { job: JobView; onStartOver: () => void }) {
  const saveLink = useRef<HTMLAnchorElement>(null);
  const autoSaved = useRef<string | null>(null);

  // Start saving without another tap. iOS asks for confirmation on its own,
  // so there the person taps the button instead.
  useEffect(() => {
    if (autoSaved.current === job.id || isIos()) {
      return;
    }
    autoSaved.current = job.id;
    saveLink.current?.click();
  }, [job.id]);

  if (!job.downloadUrl) {
    return null;
  }
  const minutes = job.expiresInSeconds ? Math.max(1, Math.round(job.expiresInSeconds / 60)) : null;

  return (
    <div className="ready">
      <p className="notice notice--success" role="status">
        Your file is ready{job.fileSize ? ` (${formatBytes(job.fileSize)})` : ''}.
      </p>
      <div className="ready__actions">
        <a
          ref={saveLink}
          className="button button--primary"
          href={job.downloadUrl}
          download={job.fileName ?? true}
        >
          Save to device
        </a>
        <ShareFileButton job={job} />
        <button type="button" className="button button--quiet" onClick={onStartOver}>
          Download another
        </button>
      </div>
      {minutes ? (
        <p className="hint">
          The file is deleted from our server in about {minutes}{' '}
          {minutes === 1 ? 'minute' : 'minutes'}.
        </p>
      ) : null}
    </div>
  );
}

const MAX_SHARE_BYTES = 150 * 1024 * 1024;

type ShareState =
  | { name: 'idle' }
  | { name: 'preparing' }
  | { name: 'prepared'; file: File }
  | { name: 'unavailable' };

/**
 * Hand the file to the system share sheet, which on phones includes
 * "Save to Photos". Browsers only allow sharing right after a tap, so a large
 * file is fetched first and shared on a second tap.
 */
function ShareFileButton({ job }: { job: JobView }) {
  const [share, setShare] = useState<ShareState>({ name: 'idle' });
  const supported =
    typeof navigator.share === 'function' &&
    typeof navigator.canShare === 'function' &&
    job.downloadUrl !== null &&
    (job.fileSize ?? 0) <= MAX_SHARE_BYTES;

  if (!supported || share.name === 'unavailable') {
    return null;
  }

  const send = async (file: File): Promise<boolean> => {
    if (!navigator.canShare({ files: [file] })) {
      setShare({ name: 'unavailable' });
      return true;
    }
    try {
      await navigator.share({ files: [file] });
      return true;
    } catch (error) {
      // "NotAllowedError" means the tap is too old: ask for one more tap.
      return !(error instanceof DOMException && error.name === 'NotAllowedError');
    }
  };

  const onClick = async () => {
    if (share.name === 'prepared') {
      await send(share.file);
      return;
    }
    if (!job.downloadUrl) {
      return;
    }
    setShare({ name: 'preparing' });
    try {
      const response = await fetch(job.downloadUrl);
      if (!response.ok) {
        throw new Error('file unavailable');
      }
      const blob = await response.blob();
      const file = new File([blob], job.fileName ?? 'download', { type: blob.type });
      const done = await send(file);
      setShare(done ? { name: 'idle' } : { name: 'prepared', file });
    } catch {
      setShare({ name: 'unavailable' });
    }
  };

  const label =
    share.name === 'preparing'
      ? 'Getting ready to share'
      : share.name === 'prepared'
        ? 'Tap again to share'
        : 'Share or save to Photos';

  return (
    <button
      type="button"
      className="button button--quiet"
      disabled={share.name === 'preparing'}
      onClick={() => void onClick()}
    >
      {label}
    </button>
  );
}
