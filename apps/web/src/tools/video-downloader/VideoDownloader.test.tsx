import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router';

import type { JobView, MediaInfo } from './types.ts';
import VideoDownloader from './VideoDownloader.tsx';

const MEDIA: MediaInfo = {
  url: 'https://www.tiktok.com/@a/video/1',
  platform: { id: 'tiktok', name: 'TikTok' },
  title: 'A short clip',
  uploader: 'Someone',
  durationSeconds: 34,
  thumbnailUrl: null,
  videoOptions: [
    { id: 'best', label: 'Original (1080p)', approxBytes: 12 * 1024 * 1024 },
    { id: '720', label: '720p', approxBytes: null },
  ],
  audioOptions: [{ id: '320', label: 'MP3 320 kbps', approxBytes: null }],
};

function job(overrides: Partial<JobView>): JobView {
  return {
    id: 'job-1234567890abcdef',
    status: 'downloading',
    kind: 'video',
    progress: 0.4,
    fileName: null,
    fileSize: null,
    downloadUrl: null,
    expiresInSeconds: null,
    error: null,
    ...overrides,
  };
}

function json(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { 'Content-Type': 'application/json' },
  });
}

function renderTool(address = '/tools/video-downloader') {
  render(
    <MemoryRouter initialEntries={[address]}>
      <VideoDownloader />
    </MemoryRouter>,
  );
}

type FetchMock = ReturnType<typeof vi.fn<typeof fetch>>;

function mockFetch(): FetchMock {
  const mock = vi.fn<typeof fetch>();
  vi.stubGlobal('fetch', mock);
  return mock;
}

function bodyOf(mock: FetchMock, call: number): unknown {
  const init = mock.mock.calls[call]?.[1];
  return JSON.parse(typeof init?.body === 'string' ? init.body : 'null');
}

afterEach(() => {
  vi.unstubAllGlobals();
  window.localStorage.clear();
});

describe('VideoDownloader', () => {
  it('names the platform as soon as a link is typed', async () => {
    mockFetch();
    renderTool();
    await userEvent.type(screen.getByLabelText('Video link'), 'https://youtu.be/abc');
    expect(screen.getByText('YouTube link')).toBeInTheDocument();
  });

  it('finds a video, then lets the person pick a quality and download it', async () => {
    const fetchMock = mockFetch();
    fetchMock
      .mockResolvedValueOnce(json(MEDIA))
      .mockResolvedValueOnce(json(job({ status: 'queued', progress: 0 }), 202))
      .mockResolvedValueOnce(
        json(
          job({
            status: 'ready',
            progress: 1,
            fileName: 'A short clip.mp4',
            fileSize: 1024 * 1024,
            downloadUrl: '/api/v1/media/jobs/job-1234567890abcdef/file',
            expiresInSeconds: 900,
          }),
        ),
      );

    renderTool();
    await userEvent.type(screen.getByLabelText('Video link'), MEDIA.url);
    await userEvent.click(screen.getByRole('button', { name: 'Find video' }));

    expect(await screen.findByRole('heading', { name: 'A short clip' })).toBeInTheDocument();
    expect(screen.getByText('TikTok, Someone, 0:34')).toBeInTheDocument();
    expect(screen.getByRole('radio', { name: /Original \(1080p\)/ })).toBeChecked();
    expect(screen.getByText('about 12.0 MB')).toBeInTheDocument();

    await userEvent.click(screen.getByRole('radio', { name: '720p' }));
    await userEvent.click(screen.getByRole('button', { name: 'Download video' }));

    expect(bodyOf(fetchMock, 1)).toEqual({ url: MEDIA.url, kind: 'video', quality: '720' });

    const save = await screen.findByRole('link', { name: 'Save to device' }, { timeout: 4000 });
    expect(save).toHaveAttribute('href', '/api/v1/media/jobs/job-1234567890abcdef/file');
    expect(save).toHaveAttribute('download', 'A short clip.mp4');
    expect(screen.getByText(/Your file is ready \(1.0 MB\)/)).toBeInTheDocument();
  });

  it('switches to MP3 and sends the audio quality', async () => {
    const fetchMock = mockFetch();
    fetchMock
      .mockResolvedValueOnce(json(MEDIA))
      .mockResolvedValueOnce(json(job({ kind: 'audio', status: 'queued' }), 202))
      .mockResolvedValue(json(job({ kind: 'audio', status: 'processing' })));

    renderTool();
    await userEvent.type(screen.getByLabelText('Video link'), MEDIA.url);
    await userEvent.click(screen.getByRole('button', { name: 'Find video' }));
    await userEvent.click(await screen.findByRole('radio', { name: 'Audio (MP3)' }));
    await userEvent.click(screen.getByRole('button', { name: 'Download MP3' }));

    await waitFor(() => {
      expect(bodyOf(fetchMock, 1)).toEqual({ url: MEDIA.url, kind: 'audio', quality: '320' });
    });
    expect(await screen.findByText('Converting to MP3', {}, { timeout: 4000 })).toBeInTheDocument();
  });

  it('starts by itself when a link is shared from another app', async () => {
    const fetchMock = mockFetch();
    fetchMock.mockResolvedValueOnce(json(MEDIA));

    renderTool(
      '/tools/video-downloader?title=Nice&text=Watch%20this%20https%3A%2F%2Fvm.tiktok.com%2FZM1%2F',
    );

    expect(await screen.findByRole('heading', { name: 'A short clip' })).toBeInTheDocument();
    expect(screen.getByLabelText('Video link')).toHaveValue('https://vm.tiktok.com/ZM1/');
    expect(bodyOf(fetchMock, 0)).toEqual({ url: 'https://vm.tiktok.com/ZM1/' });
  });

  it('shows the server message when a link cannot be used', async () => {
    mockFetch().mockResolvedValueOnce(
      json({ error: { code: 'login_required', message: 'This video is private.' } }, 422),
    );
    renderTool();
    await userEvent.type(screen.getByLabelText('Video link'), 'https://www.instagram.com/p/x/');
    await userEvent.click(screen.getByRole('button', { name: 'Find video' }));
    expect(await screen.findByRole('alert')).toHaveTextContent('This video is private.');
  });

  it('explains a failed download and lets the person try again', async () => {
    mockFetch()
      .mockResolvedValueOnce(json(MEDIA))
      .mockResolvedValueOnce(
        json({ error: { code: 'busy', message: 'The service is busy right now.' } }, 503),
      );
    renderTool();
    await userEvent.type(screen.getByLabelText('Video link'), MEDIA.url);
    await userEvent.click(screen.getByRole('button', { name: 'Find video' }));
    await userEvent.click(await screen.findByRole('button', { name: 'Download video' }));

    expect(await screen.findByRole('alert')).toHaveTextContent('The service is busy right now.');
    expect(screen.getByRole('button', { name: 'Download video' })).toBeEnabled();
  });
});
