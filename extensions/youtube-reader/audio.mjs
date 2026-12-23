import { execFile } from 'node:child_process';
import { promisify } from 'node:util';
import { access, readFile, lstat } from 'node:fs/promises';
import { constants } from 'node:fs';
import { join } from 'node:path';

const run = promisify(execFile);
const windowSeconds = 600;
const sampleRate = 16000;

export function audioSource(metadata) {
  if (
    metadata.availability !== 'public' ||
    metadata.is_live ||
    !['was_live', 'not_live', 'post_live'].includes(metadata.live_status) ||
    !Number.isFinite(metadata.duration) ||
    metadata.duration <= 0 ||
    metadata.duration > 14400
  )
    return;
  const formats = (metadata.formats ?? []).filter((f) => {
    if (f.protocol !== 'https' || f.ext !== 'm4a' || f.vcodec !== 'none' || f.has_drm || !f.url)
      return false;
    try {
      const u = new URL(f.url);
      return (
        u.protocol === 'https:' &&
        u.hostname.endsWith('.googlevideo.com') &&
        !u.username &&
        !u.password &&
        !u.port
      );
    } catch {
      return false;
    }
  });
  // A multilingual video can have a lower-bitrate dub than its original track.
  const isOriginal = (f) => /\boriginal\b/i.test(f.format_note ?? '');
  const matchesLanguage = (f) => Boolean(f.language && f.language === metadata.language);
  return formats.sort(
    (a, b) =>
      Number(isOriginal(b)) - Number(isOriginal(a)) ||
      (b.language_preference ?? -1) - (a.language_preference ?? -1) ||
      Number(matchesLanguage(b)) - Number(matchesLanguage(a)) ||
      (a.abr || Infinity) - (b.abr || Infinity),
  )[0];
}

export async function speechToolsAvailable(bin) {
  try {
    await Promise.all(['whisper-cli', 'ffmpeg'].map((name) => access(join(bin, name), constants.X_OK)));
    await access(join(bin, 'ggml-base.bin'), constants.R_OK);
    return true;
  } catch {
    return false;
  }
}

function wavHeader(bytes) {
  const h = Buffer.alloc(44);
  h.write('RIFF');
  h.writeUInt32LE(36 + bytes, 4);
  h.write('WAVEfmt ', 8);
  h.writeUInt32LE(16, 16);
  h.writeUInt16LE(1, 20);
  h.writeUInt16LE(1, 22);
  h.writeUInt32LE(sampleRate, 24);
  h.writeUInt32LE(sampleRate * 2, 28);
  h.writeUInt16LE(2, 32);
  h.writeUInt16LE(16, 34);
  h.write('data', 36);
  h.writeUInt32LE(bytes, 40);
  return h;
}

export async function transcribeWindow(state, bin, options, current) {
  const start = state.covered,
    duration = Math.min(windowSeconds, state.info.duration - start);
  const bytes = Math.ceil(duration * sampleRate) * 2;
  current();
  const { stdout: pcm } = await run(
    join(bin, 'ffmpeg'),
    [
      '-nostdin',
      '-v',
      'error',
      '-rw_timeout',
      '15000000',
      '-request_size',
      '1048576',
      '-initial_request_size',
      '131072',
      '-multiple_requests',
      '1',
      '-tls_verify',
      '1',
      '-protocol_whitelist',
      'https,tls,tcp',
      '-ss',
      String(start),
      '-f',
      'mov',
      '-i',
      state.format.url,
      '-t',
      String(duration),
      '-vn',
      '-sn',
      '-dn',
      '-ac',
      '1',
      '-ar',
      String(sampleRate),
      '-f',
      's16le',
      'pipe:1',
    ],
    { ...options, encoding: 'buffer', timeout: 65000, maxBuffer: bytes + 65536 },
  );
  current();
  if (!pcm.length || pcm.length % 2 || pcm.length > bytes + 2 || pcm.length < bytes - 2 * sampleRate * 0.25)
    throw Error('Incomplete audio window');
  const prefix = join(options.cwd, 'speech');
  const task = run(
    join(bin, 'whisper-cli'),
    [
      '-m',
      join(bin, 'ggml-base.bin'),
      '-l',
      state.language,
      '-bs',
      '1',
      '-bo',
      '1',
      '-oj',
      '-of',
      prefix,
      '-f',
      '-',
    ],
    { ...options, timeout: 120000, maxBuffer: 1024 * 1024 },
  );
  task.child.stdin.on('error', () => {}); // execFile reports child failure and cancellation.
  task.child.stdin.write(wavHeader(pcm.length));
  task.child.stdin.end(pcm);
  await task;
  current();
  const file = prefix + '.json';
  const info = await lstat(file);
  if (!info.isFile() || info.nlink !== 1 || info.size > 2 * 1024 * 1024)
    throw Error('Speech result too large');
  const output = JSON.parse(await readFile(file, 'utf8'));
  if (!Array.isArray(output.transcription)) throw Error('Missing speech result');
  const lines = output.transcription
    .map((segment) => {
      const offset = segment.offsets?.from;
      if (
        !Number.isFinite(offset) ||
        offset < 0 ||
        offset > duration * 1000 + 1000 ||
        typeof segment.text !== 'string'
      )
        throw Error('Invalid speech segment');
      const t = new Date(start * 1000 + offset).toISOString().slice(11, 23);
      return segment.text.trim() ? t + ' ' + segment.text.trim() : '';
    })
    .filter(Boolean);
  return { text: lines.join('\n'), end: start + duration };
}
