import type { AxiosInstance } from 'axios';
import type { AudioOutput } from './audio-output';
import { BAR_COUNT } from './waveform';
import { peaksFromSamples } from './levels';

export interface Clip {
  /** Plays from memory, so a repeat costs no network. */
  objectUrl: string;
  /** Bar heights, one per waveform bar. */
  peaks: number[];
}

export interface ClipLoaderDeps {
  fetchBytes: (url: string) => Promise<ArrayBuffer>;
  /** Decoded samples of the first channel. */
  decode: (bytes: ArrayBuffer) => Promise<Float32Array>;
  createObjectUrl: (bytes: ArrayBuffer, url: string) => string;
  revokeObjectUrl: (url: string) => void;
  bars?: number;
}

export interface ClipLoader {
  load: (url: string) => Promise<Clip>;
  /** The clip if it is already in memory. Never waits, never fetches. */
  peek: (url: string) => Clip | null;
  dispose: () => void;
}

/**
 * Downloads each clip once and keeps it, so the waveform and the audio element
 * share a single fetch. The gateway serves audio with no cache headers
 * (`routes/session.py:1269`), so without this the browser is free to download
 * the same clip again for every play.
 *
 * A failure is not cached: the waveform falls back to its decorative shape and
 * a later authenticated attempt is free to try again.
 */
export function createClipLoader(deps: ClipLoaderDeps): ClipLoader {
  const { fetchBytes, decode, createObjectUrl, revokeObjectUrl, bars = BAR_COUNT } = deps;

  const clips = new Map<string, Clip>();
  const inFlight = new Map<string, Promise<Clip>>();

  return {
    async load(url) {
      const held = clips.get(url);
      if (held !== undefined) {
        return held;
      }

      const running = inFlight.get(url);
      if (running !== undefined) {
        return running;
      }

      const attempt = (async () => {
        const bytes = await fetchBytes(url);
        const samples = await decode(bytes);
        const clip: Clip = {
          objectUrl: createObjectUrl(bytes, url),
          peaks: peaksFromSamples(samples, bars),
        };
        clips.set(url, clip);
        return clip;
      })().finally(() => {
        inFlight.delete(url);
      });

      inFlight.set(url, attempt);
      return attempt;
    },

    peek(url) {
      return clips.get(url) ?? null;
    },

    dispose() {
      for (const clip of clips.values()) {
        revokeObjectUrl(clip.objectUrl);
      }
      clips.clear();
      inFlight.clear();
    },
  };
}

/**
 * The real thing: fetch, decode through Web Audio, keep the bytes as a blob.
 * Decodes on the shared output's context rather than opening one of its own;
 * playback uses that same context, the one a gesture unlocks.
 */
export function createBrowserClipLoader(http: AxiosInstance, output: AudioOutput): ClipLoader {
  return createClipLoader({
    fetchBytes: async (url) => {
      const response = await http.get<ArrayBuffer>(url, {
        responseType: 'arraybuffer',
      });
      return response.data;
    },

    // decodeAudioData detaches the buffer it is given, so it gets a copy —
    // otherwise the bytes would be gone before the blob could be made.
    decode: async (bytes) => {
      const decoded = await output.context().decodeAudioData(bytes.slice(0));
      return decoded.getChannelData(0);
    },

    createObjectUrl: (bytes, url) => {
      const type = url.endsWith('.mp3') ? 'audio/mpeg' : 'audio/wav';
      return URL.createObjectURL(new Blob([bytes], { type }));
    },
    revokeObjectUrl: (url) => URL.revokeObjectURL(url),
  });
}
