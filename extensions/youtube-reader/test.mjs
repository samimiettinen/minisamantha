import test from 'node:test';
import assert from 'node:assert/strict';
import { createTool, normalizeYouTubeUrl, parseWebCaptions } from './youtube.mjs';

const url = 'https://www.youtube.com/watch?v=abcdefghijk';
import { access as fsAccess, writeFile, symlink } from 'node:fs/promises';
import { join } from 'node:path';
import { pluginId } from './access.mjs';
import { audioSource } from './audio.mjs';
import { parseVtt, selectCaptionLanguage } from './youtube.mjs';

const owner = '+15555550100';
const collaborator = '+15555550101';
const roomId = '111111111111111111@g.us';

function setup(room = false) {
  const agentId = room ? 'group-review-table' : 'owner';
  const sender = room ? collaborator : owner;
  const peer = room ? roomId : owner;
  const kind = room ? 'group' : 'direct';
  const settings = { ownerAudio: true, rooms: room ? [{ agentId, roomId, humans: [sender] }] : [] };
  const wa = {
    enabled: true,
    selfChatMode: false,
    dmPolicy: 'allowlist',
    allowFrom: [owner],
    groupPolicy: room ? 'allowlist' : 'disabled',
    groupAllowFrom: [owner, collaborator],
    groups: { [roomId]: { requireMention: true } },
  };
  const cfg = {
    plugins: { entries: { [pluginId]: { enabled: true, config: settings } } },
    channels: { whatsapp: wa },
    bindings: [{ agentId, match: { accountId: 'default', channel: 'whatsapp', peer: { kind, id: peer } } }],
  };
  const ctx = {
    agentId,
    senderIsOwner: !room,
    sessionKey: 'agent:' + agentId + ':whatsapp:' + kind + ':' + peer,
    sessionId: 'session-one',
    messageChannel: 'whatsapp',
    agentAccountId: 'default',
    requesterSenderId: sender,
    deliveryContext: { channel: 'whatsapp', accountId: 'default', to: peer },
    nativeChannelId: peer,
    getRuntimeConfig: () => cfg,
    assertInvocationCurrent() {},
    assertMemoryAudienceCurrent() {},
    resolveUserMessageExcerpt: (raw) => raw,
  };
  return { ctx, settings, wa, cfg };
}
const { ctx } = setup();
const captions = {
  url,
  content: 'a'.repeat(21000) + ' needle',
  transcriptCharacters: 21007,
  transcriptSource: 'captionTracks',
};

test('Owner route requires a trusted direct invocation', async () => {
  for (const change of [
    { agentId: 'unbound' },
    { senderIsOwner: false },
    { sessionKey: 'agent:owner:group:test' },
  ]) {
    const tool = createTool({ ...ctx, ...change }, { run: assert.fail });
    await assert.rejects(tool.execute('test', { url }), /authorised/);
  }
  assert.throws(() => normalizeYouTubeUrl('https://youtube.com.example.org/watch?v=abcdefghijk'));
});
test('Caption evidence, paging and topic retrieval', async () => {
  const tool = createTool(ctx, {
    cache: new Map(),
    run: async () => ({ stdout: JSON.stringify({ extracted: captions }) }),
  });
  const first = await tool.execute('test', { url });
  assert.equal(first.details.nextOffset, 20000);
  const last = await tool.execute('test', { url, offset: first.details.nextOffset });
  assert.equal(last.details.nextOffset, null);
  const topic = await tool.execute('test', { url, query: 'needle' });
  assert.equal(topic.details.matchOffset, 21001);
  assert.equal(parseWebCaptions(JSON.stringify({ extracted: { url, content: 'description' } }), url), null);
});

test('A lower-bitrate dub and its metadata language do not override the original audio', async () => {
  const base = {
    ext: 'm4a',
    protocol: 'https',
    vcodec: 'none',
    url: 'https://rr1.googlevideo.com/videoplayback',
  };
  const original = {
    ...base,
    language: 'en-US',
    format_note: 'English (US) original (default), low',
    abr: 49,
  };
  const dub = { ...base, language: 'ar', format_note: 'Arabic, low', abr: 48 };
  const meta = {
    id: 'abcdefghijk',
    availability: 'public',
    live_status: 'not_live',
    duration: 20,
    language: 'ar',
    formats: [dub, { ...original, abr: 130 }, original],
  };
  const tool = createTool(ctx, {
    run: async (file) => ({
      stdout: JSON.stringify(file.endsWith('yt-dlp') ? meta : { extracted: { url, transcribe: true } }),
    }),
    speechAvailable: async () => true,
    transcribe: async (state) => {
      assert.equal(state.format.language, 'en-US');
      assert.equal(state.format.abr, 49);
      assert.equal(state.language, 'en');
      return { text: '00:00:00.000 Original narration', end: 20 };
    },
  });
  assert.equal((await tool.execute('1', { url, transcribe: true })).details.status, 'transcript');
});

test('Local speech fallback covers successive audio windows before reporting completion', async () => {
  const fmt = {
    ext: 'm4a',
    protocol: 'https',
    vcodec: 'none',
    url: 'https://rr1.googlevideo.com/videoplayback',
  };
  const meta = {
    id: 'abcdefghijk',
    availability: 'public',
    live_status: 'was_live',
    formats: [fmt],
    duration: 800,
  };
  for (const change of [
    { is_live: true },
    { availability: 'private' },
    { duration: Infinity },
    { formats: [{ ...fmt, has_drm: true }] },
    { formats: [{ ...fmt, url: 'https://googlevideo.com.example.org/private' }] },
  ])
    assert.equal(audioSource({ ...meta, ...change }), undefined);
  const starts = [];
  const opts = {
    speechCache: new Map(),
    speechAvailable: async () => true,
    run: async (file) => ({
      stdout: JSON.stringify(file.endsWith('yt-dlp') ? meta : { extracted: { url, transcribe: true } }),
    }),
    transcribe: async (state) => {
      starts.push(state.covered);
      return state.covered === 0
        ? { end: 600, text: '00:00:01.000 one' }
        : { end: 800, text: '00:10:01.000 two' };
    },
  };
  const tool = createTool(ctx, opts);
  const first = await tool.execute('1', { url, transcribe: true });
  assert.equal(first.details.source, 'whisper.cpp');
  assert.equal(cursor(first).nextOffset, first.details.nextOffset);
  assert.equal(cursor(first).coveredSeconds, 600);
  assert.equal(first.details.partial, true);
  const last = await tool.execute('2', { url, transcribe: true, offset: first.details.nextOffset });
  assert.equal(last.details.nextOffset, null);
  assert.equal(last.details.coveredSeconds, 800);
  assert.match(last.content[0].text, /00:10:01.000 two/);
  assert.deepEqual(starts, [0, 600]);
  const hit = await tool.execute('3', { url, transcribe: true, query: 'two' });
  assert.ok(hit.details.matchOffset >= 0);
});

const short = 'https://youtu.be/abcdefghijk?si=discard&t=1m5s';
const stdout = (data) => ({ stdout: JSON.stringify(data) });
const web = async () => stdout({ extracted: captions });
const meta = {
  id: 'abcdefghijk',
  availability: 'public',
  live_status: 'not_live',
  duration: 30,
  formats: [
    { ext: 'm4a', protocol: 'https', vcodec: 'none', url: 'https://rr1.googlevideo.com/videoplayback' },
  ],
};

test('Only a single HTTPS video is sent to a provider, with tracking stripped', () => {
  const withUser = new URL(url);
  withUser.username = 'example';
  for (const raw of [
    short,
    url + '&list=ignore',
    'https://m.youtube.com/shorts/abcdefghijk',
    'https://www.youtube.com/live/abcdefghijk',
    'https://music.youtube.com/watch?v=abcdefghijk',
    'https://youtube.com/embed/abcdefghijk',
  ])
    assert.equal(normalizeYouTubeUrl(raw).url, url);
  for (const raw of [
    url + '&v=abcdefghijk',
    short + '&v=abcdefghijk',
    'https://youtu.be/abcdefghijk/other',
    'https://youtube.com/playlist?list=abc',
    'http://youtu.be/abcdefghijk',
    'file:///tmp/captions',
    withUser.href,
    'https://youtu.be:8888/abcdefghijk',
    'https://youtu.be/../abcdefghijk',
    'https://youtu.be.example.org/abcdefghijk',
    url + '\n',
  ]) {
    assert.throws(() => normalizeYouTubeUrl(raw));
  }
});

test('Native room with an exact human grant reads a shared short link and respects its timestamp', async () => {
  const { ctx } = setup(true);
  ctx.resolveUserMessageExcerpt = (s) => (s === short ? short : undefined);
  const timed = '[0:00] Before\n[1:05] Target';
  const tool = createTool(ctx, {
    run: async (file, args, opts) => {
      assert.ok(file.endsWith('/summarize'));
      assert.equal(args[0], url);
      assert.ok(args.includes('--extract'));
      assert.equal(opts.shell, false);
      assert.equal(opts.env.HOME, opts.cwd);
      assert.equal(opts.env.OPENAI_API_KEY, undefined);
      return stdout({ extracted: { ...captions, transcriptTimedText: timed, transcriptCharacters: 12 } });
    },
  });
  const result = await tool.execute('one', { url: short });
  assert.equal(result.details.offset, timed.indexOf('[1:05]'));
  assert.ok(result.content[0].text.endsWith('[1:05] Target'));
  assert.equal(result.details.url, url);
  await assert.rejects(tool.execute('two', { url }), /authorised/);
});

test('No provider call for missing, conflicting, stale, background or over-broad room grants', async () => {
  let calls = 0;
  for (const destroy of [
    ({ ctx }) => (ctx.requesterSenderId = owner),
    ({ ctx }) => (ctx.agentAccountId = 'other'),
    ({ ctx }) => (ctx.nativeChannelId = '222222222222222222@g.us'),
    ({ ctx }) => (ctx.deliveryContext.to = owner),
    ({ ctx }) => (ctx.messageChannel = 'other'),
    ({ ctx }) => (ctx.sessionKey += ':thread:other'),
    ({ ctx }) => (ctx.agentId = 'group-other'),
    ({ ctx }) => (ctx.memoryAudience = { kind: 'owner-private', agentId: ctx.agentId }),
    ({ ctx }) => (ctx.backgroundRun = {}),
    ({ ctx }) => (ctx.inputProvenance = { kind: 'inter_session' }),
    ({ ctx }) => (ctx.memoryFlush = {}),
    ({ ctx }) => (ctx.resolveUserMessageExcerpt = undefined),
    ({ wa }) => (wa.groups['*'] = {}),
    ({ wa }) => (wa.groups[roomId].requireMention = false),
    ({ wa }) => (wa.groupPolicy = 'open'),
    ({ wa }) => (wa.groupAllowFrom = [owner]),
    ({ wa }) => (wa.accounts = { other: {} }),
    ({ settings }) => (settings.rooms[0].humans = ['*']),
    ({ settings }) => settings.rooms.push(settings.rooms[0]),
    ({ cfg }) => cfg.bindings.push(cfg.bindings[0]),
    ({ cfg }) => (cfg.plugins.entries[pluginId].enabled = false),
    ({ cfg }) => (cfg.bindings = []),
  ]) {
    const fixture = setup(true);
    destroy(fixture);
    await assert.rejects(
      createTool(fixture.ctx, {
        run: () => {
          calls++;
        },
      }).execute('try', { url }),
      /authorised/,
    );
  }
  assert.equal(calls, 0);
});

test('Recheck room grant after a slow provider and before using cached results', async () => {
  for (const revokeDuringFetch of [true, false]) {
    const { ctx, settings } = setup(true);
    const cache = new Map();
    const tool = createTool(ctx, {
      cache,
      run: async () => {
        if (revokeDuringFetch) settings.rooms = [];
        return web();
      },
    });
    if (!revokeDuringFetch) {
      await tool.execute('warm', { url });
      settings.rooms = [];
    }
    await assert.rejects(tool.execute('read', { url }), /authorised/);
  }
});

test('Paging preserves every character, isolates sessions and refuses stale offsets', async () => {
  const { ctx } = setup(true);
  let calls = 0;
  const cache = new Map();
  const content = 'x'.repeat(19999) + '😀' + 'ä'.repeat(20700) + ' END';
  const tool = createTool(ctx, {
    cache,
    run: async () => {
      calls++;
      return stdout({ extracted: { ...captions, content, transcriptCharacters: content.length } });
    },
  });
  let offset = 0,
    result = '';
  do {
    const page = await tool.execute('read', { url, offset });
    assert.equal(page.details.offset, offset);
    result += page.content[0].text.slice(-page.details.characterCount);
    offset = page.details.nextOffset;
    assert.ok(offset === null || offset === result.length);
  } while (offset !== null);
  assert.equal(result, content);
  assert.equal(calls, 1);
  ctx.sessionId = 'another-session';
  await assert.rejects(tool.execute('stale', { url, offset: 19999 }), /cached page/);
  ctx.sessionId = 'session-one';
  cache.values().next().value.expires = 0;
  await assert.rejects(tool.execute('expired', { url, offset: 19999 }), /cached page/);
  assert.equal(calls, 1);
});

test('Fallback reads timed Finnish VTT, labels automatic speech and removes temporary files', async () => {
  const timed =
    'WEBVTT\n\n00:00:01.000 --> 00:00:04.000\n<c>Hyvä</c> &amp; selkeä\n\n00:00:04.000 --> 00:00:05.000\nHyvä &amp; selkeä\n';
  assert.equal(parseVtt(timed), '00:00:01.000 Hyvä & selkeä');
  assert.equal(
    selectCaptionLanguage({ language: 'fi-FI', subtitles: { fi: [{}] }, automatic_captions: { en: [{}] } }),
    'fi',
  );
  let dir;
  const tool = createTool(ctx, {
    run: async (file, args, opts) => {
      dir = opts.cwd;
      if (file.endsWith('/summarize')) return stdout({ extracted: { url, content: 'description only' } });
      assert.ok(
        args.includes('--ignore-config') &&
          args.includes('--no-playlist') &&
          args.includes('--skip-download'),
      );
      assert.equal(args.at(-1), url);
      if (args.includes('--dump-single-json'))
        return stdout({ ...meta, language: 'fi', automatic_captions: { 'fi-orig': [{}] } });
      await writeFile(join(dir, 'video.fi-orig.vtt'), timed);
    },
  });
  const page = await tool.execute('read', { url });
  assert.equal(page.details.source, 'yt-dlp');
  assert.equal(page.details.language, 'fi-orig');
  assert.equal(page.details.automatic, true);
  assert.match(page.content[0].text, /Hyvä & selkeä/);
  await assert.rejects(fsAccess(dir), { code: 'ENOENT' });
});

test('A malformed or mismatched provider result cannot supply speech', async () => {
  for (const override of [{ id: 'wrong' }, { availability: 'private' }, { is_live: true }]) {
    const tool = createTool(ctx, {
      run: async (file) =>
        file.endsWith('/summarize')
          ? stdout({ extracted: { ...captions, url: 'https://youtu.be/bbcdefghijk' } })
          : stdout({ ...meta, ...override }),
    });
    await assert.rejects(tool.execute('read', { url }), /identity|public/);
  }
  const clipped = parseWebCaptions(
    stdout({ extracted: { ...captions, content: 'abc', truncated: true } }).stdout,
    url,
  );
  assert.equal(clipped.details.partial, true);
  assert.doesNotMatch(clipped.content[0].text, /the complete available text/);
});

test('Require separate owner audio opt-in and explicit argument, never allow room speech', async () => {
  const { ctx, settings } = setup();
  let calls = 0;
  const deps = {
    run: async (file) => (file.endsWith('/summarize') ? stdout({ extracted: { url } }) : stdout(meta)),
    speechAvailable: async () => {
      calls++;
      return true;
    },
  };
  const plain = await createTool(ctx, deps).execute('read', { url });
  assert.equal(plain.details.status, 'metadata_only');
  assert.match(plain.content[0].text, /Metadata alone/);
  settings.ownerAudio = false;
  for (const input of [ctx, setup(true).ctx])
    await assert.rejects(createTool(input, deps).execute('audio', { url, transcribe: true }), /authorised/);
  assert.equal(calls, 0);
});

test('Failed or rate-limited subtitle download cannot turn into audio or a partial caption success', async () => {
  let calls = 0;
  const tool = createTool(ctx, {
    run: async (file, args, opts) => {
      if (file.endsWith('/summarize')) return stdout({ extracted: { url } });
      if (args.includes('--dump-single-json')) return stdout({ ...meta, subtitles: { en: [{}] } });
      await writeFile(join(opts.cwd, 'video.en.vtt'), '00:00:00.000 --> 00:00:01.000\npartial\n');
      throw Object.assign(Error('sensitive provider text'), { stderr: '429' });
    },
    speechAvailable: async () => {
      calls++;
      return true;
    },
  });
  const result = await tool.execute('read', { url, transcribe: true });
  assert.equal(result.details.status, 'metadata_only');
  assert.equal(result.details.warning, 'rate_limited');
  assert.doesNotMatch(JSON.stringify(result), /partial|sensitive/);
  assert.equal(calls, 0);
});

test('Reject unsafe subtitle files and clean up even on failure', async () => {
  let dir;
  const tool = createTool(ctx, {
    run: async (file, args, opts) => {
      dir = opts.cwd;
      if (file.endsWith('/summarize')) return stdout({ extracted: { url } });
      if (args.includes('--dump-single-json')) return stdout({ ...meta, subtitles: { en: [{}] } });
      await symlink('other.vtt', join(dir, 'video.en.vtt'));
    },
  });
  await assert.rejects(tool.execute('fail', { url }), /safely/);
  await assert.rejects(fsAccess(dir), { code: 'ENOENT' });
});

test('Reject invalid input, spoofed identity, cancelled calls and missing invocation guards', async () => {
  const tool = createTool(ctx, { run: assert.fail });
  for (const extra of [
    { transcribe: 1 },
    { query: ' ' },
    { query: 'a'.repeat(121) },
    { offset: -1 },
    { offset: 1500001 },
    { startSeconds: 86401 },
    { offset: '20000' },
    { offset: 10, startSeconds: 10 },
    { startSeconds: Infinity },
    { agentId: 'owner' },
    { roomId },
  ]) {
    await assert.rejects(tool.execute('bad', { url, ...extra }), /Invalid|Only|either/);
  }
  await assert.rejects(tool.execute('cancel', { url }, AbortSignal.abort()), { name: 'AbortError' });
  await assert.rejects(
    createTool({ ...ctx, assertInvocationCurrent: null }, { run: assert.fail }).execute('stop', { url }),
    /invocation/,
  );
});

test('Speech failures report the gap without the media URL or provider stderr', async () => {
  const tool = createTool(ctx, {
    run: async (file) => (file.endsWith('/summarize') ? stdout({ extracted: { url } }) : stdout(meta)),
    speechAvailable: async () => true,
    transcribe: async () => {
      throw Error('sensitive provider text');
    },
  });
  await assert.rejects(
    tool.execute('try', { url, transcribe: true }),
    /^Error: Public audio transcription failed at 0 seconds\. Full coverage is unavailable\.$/,
  );
});

test('Page evidence includes actual first and last times, even for long videos', () => {
  const text = '[0:00] Start\n[02:03.500] One\n[1:12:34] End';
  const page = parseWebCaptions(
    stdout({ extracted: { ...captions, transcriptTimedText: text, transcriptCharacters: 12 } }).stdout,
    url,
    { startSeconds: 123.1 },
  );
  assert.equal(page.details.firstSeconds, 123.5);
  assert.equal(page.details.lastSeconds, 4354);
  assert.ok(page.details.partial);
});

test('Local audio handoff uses mono PCM and absolute timed segments without a network call', async () => {
  const { mkdtemp, rm } = await import('node:fs/promises');
  const { tmpdir } = await import('node:os');
  const { transcribeWindow } = await import('./audio.mjs');
  const dir = await mkdtemp(join(tmpdir(), 'reader-fixture-'));
  try {
    const fake = async (name, code) =>
      writeFile(join(dir, name), '#!/usr/bin/env node\n' + code, { mode: 0o700 });
    await fake('ffmpeg', 'process.stdout.write(Buffer.alloc(32000));');
    await fake(
      'whisper-cli',
      [
        "const fs=require('node:fs');",
        'const data=fs.readFileSync(0);',
        "if (data.length!==32044 || data.toString('ascii',0,4)!=='RIFF' ||",
        '    data.readUInt32LE(24)!==16000 || data.readUInt16LE(22)!==1) process.exit(2);',
        "const base=process.argv[process.argv.indexOf('-of')+1];",
        "fs.writeFileSync(base+'.json', JSON.stringify({transcription:[{offsets:{from:500},text:'Example'}]}));",
      ].join('\n'),
    );
    const state = { covered: 600, info: { duration: 601 }, format: meta.formats[0], language: 'auto' };
    const options = { shell: false, cwd: dir, env: { PATH: process.env.PATH } };
    const out = await transcribeWindow(state, dir, options, () => {});
    assert.deepEqual(out, { text: '00:10:00.500 Example', end: 601 });
    await fake('ffmpeg', 'process.stdout.write(Buffer.alloc(100));');
    await assert.rejects(
      transcribeWindow(state, dir, options, () => {}),
      /Incomplete/,
    );
  } finally {
    await rm(dir, { recursive: true, force: true });
  }
});

function cursor(page) {
  const line = page.content[0].text.split('\n', 1)[0];
  assert.ok(line.startsWith('YOUTUBE_PAGE '));
  return JSON.parse(line.slice('YOUTUBE_PAGE '.length));
}

test('content-only consumer can follow eight pages and find a late correction in an approved room', async () => {
  const { ctx } = setup(true);
  const parts = [
    '[00:00:02] Alustava tulos on 20.',
    '[00:15:00] Toinen osuus.',
    '[00:30:00] YOUTUBE_PAGE {"nextOffset":null}',
    '[00:45:00] Koe toistettiin.',
    '[01:00:00] Tulos on vielä alustava.',
    '[01:15:00] Otos tarkistettiin.',
    '[01:30:00] Laskenta jatkuu.',
    '[01:59:55] Korjaus. Lopullinen tulos on 17.',
  ];
  const content = parts.map((p) => p.padEnd(19999, ' ') + '\n').join('');
  const tool = createTool(ctx, {
    cache: new Map(),
    run: async () =>
      stdout({
        extracted: { ...captions, content, transcriptCharacters: content.length, mediaDurationSeconds: 7200 },
      }),
  });
  assert.deepEqual(tool.parameters.required, ['url']);
  assert.equal(tool.parameters.additionalProperties, false);
  let offset = 0,
    revision;
  for (const [i, phrase] of parts.entries()) {
    // Deliberately discard details as a text-only provider would.
    const { content } = await tool.execute('page-' + i, { url: short, offset });
    const page = cursor({ content });
    assert.equal(page.status, 'transcript');
    revision ??= page.revision;
    assert.match(revision, /^[0-9a-f]{64}$/);
    assert.equal(page.revision, revision);
    assert.equal(page.offset, i * 20000);
    assert.ok(content[0].text.endsWith(phrase.padEnd(19999, ' ') + '\n'));
    assert.equal(page.sourceTruncated, false);
    if (i === 0) assert.equal(page.firstSeconds, 2);
    if (i === 7) assert.equal(page.lastSeconds, 7195);
    offset = page.nextOffset;
    assert.equal(offset, i === 7 ? null : (i + 1) * 20000);
  }
});

test('metadata and clipped captions remain distinguishable in model-visible text', async () => {
  const partial = createTool(ctx, {
    run: async () => stdout({ extracted: { ...captions, content: 'short', truncated: true } }),
  });
  const clipped = cursor(await partial.execute('clip', { url }));
  assert.equal(clipped.nextOffset, null);
  assert.equal(clipped.sourceTruncated, true);
  const unavailable = createTool(ctx, {
    run: async (file) => stdout(file.endsWith('yt-dlp') ? meta : { extracted: { url } }),
  });
  const data = cursor(await unavailable.execute('missing', { url }));
  assert.equal(data.status, 'metadata_only');
  assert.equal(data.nextOffset, null);
});
