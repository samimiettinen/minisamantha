import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs/promises';
import path from 'node:path';
import { pluginId, route, received, guard } from './routes.mjs';
import { attachmentReader, inspect } from './attachments.mjs';
import { pageReader, videoReader, publicUrl } from './pages.mjs';
const room = '111111111111111@g.us',
  sender = '22222222222',
  agent = 'group-alpha';
const cfg = () => ({
  agents: { entries: { [agent]: { tools: { allow: ['web_fetch'] } }, owner: {} } },
  bindings: [
    {
      agentId: agent,
      match: { channel: 'whatsapp', accountId: 'default', peer: { kind: 'group', id: room } },
    },
  ],
  channels: {
    whatsapp: {
      enabled: true,
      selfChatMode: false,
      groupAllowFrom: ['+' + sender],
      groupPolicy: 'allowlist',
      dmPolicy: 'allowlist',
      allowFrom: ['+' + sender],
      groups: { [room]: { requireMention: true } },
    },
  },
  plugins: {
    entries: {
      [pluginId]: {
        enabled: true,
        config: { routes: [{ agentId: agent, accountId: 'default', kind: 'group', peer: room, tier: 'T2' }] },
      },
    },
  },
});
const ctx = () => ({
  agentId: agent,
  messageChannel: 'whatsapp',
  agentAccountId: 'default',
  sessionKey: 'agent:' + agent + ':whatsapp:group:' + room,
  nativeChannelId: room,
  requesterSenderId: '+' + sender,
  deliveryContext: { channel: 'whatsapp', to: room, accountId: 'default' },
  getRuntimeConfig: cfg,
  assertInvocationCurrent() {},
});
const check = () => {};
test('exact group admission and live assertions', () => {
  assert.ok(route(cfg(), ctx()));
  let count = 0;
  const c = ctx();
  c.assertInvocationCurrent = () => count++;
  guard({ config: cfg() }, c);
  assert.equal(count, 1);
});
for (const [name, mutate] of Object.entries({
  wrongGroup: (c) => (c.nativeChannelId = '333333333333333@g.us'),
  wrongAgent: (c) => (c.agentId = 'owner'),
  wrongSession: (c) => (c.sessionKey = 'agent:owner:main'),
  wrongAccount: (c) => (c.agentAccountId = 'other'),
  wrongDelivery: (c) => (c.deliveryContext.to = '444444444444444@g.us'),
  wrongChannel: (c) => (c.messageChannel = 'telegram'),
  background: (c) => (c.backgroundRun = true),
  noSender: (c) => delete c.requesterSenderId,
}))
  test('reject ' + name, () => {
    const c = ctx();
    mutate(c);
    assert.equal(route(cfg(), c), undefined);
  });
for (const [name, mutate] of Object.entries({
  removedRoute: (c) => (c.plugins.entries[pluginId].config.routes = []),
  wildcardRoute: (c) => (c.plugins.entries[pluginId].config.routes[0].peer = '*'),
  tierT4: (c) => (c.plugins.entries[pluginId].config.routes[0].tier = 'T4'),
  disabledPlugin: (c) => (c.plugins.entries[pluginId].enabled = false),
  disabledGroup: (c) => (c.channels.whatsapp.groups[room].enabled = false),
  removedBinding: (c) => (c.bindings = []),
  duplicateBinding: (c) => c.bindings.push(c.bindings[0]),
  changedBinding: (c) => (c.bindings[0].agentId = 'owner'),
  deniedSender: (c) => (c.channels.whatsapp.groups[room].allowFrom = ['33333333333']),
}))
  test('reject config ' + name, () => {
    const c = cfg();
    mutate(c);
    assert.equal(route(c, ctx()), undefined);
  });
test('owner requires exact private binding and live owner identity', () => {
  const c = cfg(),
    id = '+' + sender;
  c.plugins.entries[pluginId].config.routes.push({
    agentId: 'owner',
    accountId: 'default',
    kind: 'direct',
    peer: id,
    tier: 'T1',
  });
  c.bindings.push({
    agentId: 'owner',
    match: { channel: 'whatsapp', accountId: 'default', peer: { kind: 'direct', id } },
  });
  const x = {
    ...ctx(),
    agentId: 'owner',
    sessionKey: 'agent:owner:whatsapp:direct:' + id,
    nativeChannelId: id,
    deliveryContext: { channel: 'whatsapp', accountId: 'default', to: id },
    getRuntimeConfig: () => c,
    senderIsOwner: true,
  };
  assert.ok(guard({}, x));
  assert.throws(() => guard({}, { ...x, senderIsOwner: false }));
  assert.equal(route(c, { ...x, sessionKey: 'agent:owner:main' }), undefined);
});
test('received metadata must agree', () => {
  assert.equal(received({ sessionKey: 'x' }, { sessionKey: 'y' }).sessionKey, undefined);
  const c = ctx(),
    r = received(
      { media: [], senderId: '+' + sender },
      {
        sessionKey: c.sessionKey,
        channelId: 'whatsapp',
        accountId: 'default',
        conversationId: room,
        senderId: '+' + sender,
      },
    );
  assert.ok(route(cfg(), r));
  assert.equal(
    received({ senderId: '+' + sender }, { senderId: '33333333333' }).requesterSenderId,
    undefined,
  );
});
const png = Buffer.from(
  'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+aOioAAAAASUVORK5CYII=',
  'base64',
);
async function fixture(fn) {
  const root = await fs.mkdtemp(path.join(process.cwd(), '.reader-test-'));
  try {
    await fs.mkdir(path.join(root, 'media/inbound'), { recursive: true });
    await fn(root);
  } finally {
    await fs.rm(root, { recursive: true, force: true });
  }
}
test('image native block, restart retention and no cross-room retrieval', () =>
  fixture(async (root) => {
    const file = path.join(root, 'media/inbound/image.png');
    await fs.writeFile(file, png);
    const a = attachmentReader(root),
      key = 'a'.repeat(64),
      id = await a.capture(key, { path: file, contentType: 'image/png' });
    assert.match(id, /^[a-f0-9]{64}$/);
    const b = attachmentReader(root),
      r = await b.read(key, { id }, check);
    assert.equal(r.content[1].type, 'image');
    assert.deepEqual(Buffer.from(r.content[1].data, 'base64'), png);
    assert.equal((await b.read('b'.repeat(64), {}, check)).details.attachments.length, 0);
    await assert.rejects(b.read('b'.repeat(64), { id }, check), /unavailable/);
  }));
test('UTF-8 text all pages and changed bytes rejected', () =>
  fixture(async (root) => {
    const file = path.join(root, 'media/inbound/test.md');
    await fs.writeFile(file, 'A'.repeat(11999) + '😀' + 'B'.repeat(18000));
    const a = attachmentReader(root),
      key = 'a'.repeat(64),
      id = await a.capture(key, { path: file, fileName: 'test.md' });
    let out = '',
      offset = 0;
    do {
      const r = (await a.read(key, { id, offset }, check)).details;
      out += r.text;
      offset = r.nextOffset;
    } while (offset !== null);
    assert.equal(out, await fs.readFile(file, 'utf8'));
    await fs.writeFile(file, 'changed');
    await assert.rejects(a.read(key, { id }, check), /changed/);
  }));
test('no guessed paths, remote files, symlinks, hardlinks or binary text', () =>
  fixture(async (root) => {
    const file = path.join(root, 'media/inbound/test.txt'),
      other = path.join(root, 'private.txt');
    await fs.writeFile(other, 'private');
    await fs.symlink(other, file);
    await assert.rejects(inspect(file, root));
    const a = attachmentReader(root),
      key = 'a'.repeat(64);
    assert.equal(await a.capture(key, { path: other }), undefined);
    assert.equal(await a.capture(key, { path: file, remoteHost: 'elsewhere' }), undefined);
    await fs.rm(file);
    await fs.link(other, file);
    await assert.rejects(inspect(file, root));
    await fs.rm(file);
    await fs.writeFile(file, Buffer.from([0, 1, 2, 3]));
    assert.equal(await a.capture(key, { path: file }), undefined);
  }));
test('attachment expiry and invocation revocation', () =>
  fixture(async (root) => {
    const file = path.join(root, 'media/inbound/test.txt');
    await fs.writeFile(file, 'hello');
    const a = attachmentReader(root),
      key = 'a'.repeat(64),
      id = await a.capture(key, { path: file });
    await assert.rejects(
      a.read(key, { id }, () => {
        throw Error('expired invocation');
      }),
      /expired invocation/,
    );
    const index = path.join(root, 'scoped-reader-index', key, id + '.json');
    const data = JSON.parse(await fs.readFile(index));
    data.expiry = Date.now() - 1;
    await fs.writeFile(index, JSON.stringify(data));
    await assert.rejects(a.read(key, { id }, check), /unavailable/);
  }));
test('public URL syntax does not accept credentials or non-HTTPS', () => {
  for (const u of [
    'http://example.org',
    'https://user:pass@example.org',
    'file:///etc/passwd',
    'https://example.org:8443',
  ])
    assert.throws(() => publicUrl(u));
  assert.equal(publicUrl('https://example.org/test'), 'https://example.org/test');
});
test('article complete text, next offset and scope enforcement', async () => {
  const text = 'abc'.repeat(12000),
    read = pageReader(async () => ({ status: 200, text, truncated: false }));
  let r = (await read('a', { url: 'https://example.org' }, check)).details;
  let got = r.text;
  await assert.rejects(read('b', { token: r.token, offset: r.nextOffset }, check), /Expired/);
  await assert.rejects(read('a', { token: r.token, offset: r.nextOffset + 1 }, check), /order/);
  while (r.nextOffset !== null) {
    r = (await read('a', { token: r.token, offset: r.nextOffset }, check)).details;
    got += r.text;
  }
  assert.equal(got, text);
  assert.equal(r.complete, true);
  await assert.rejects(read('a', { token: r.token, offset: 0 }, check));
});
test('clipped or spilled articles never report complete', async () => {
  for (const extra of [{ truncated: true }, { truncated: false, spill: { path: 'not read' } }]) {
    const r = (
      await pageReader(async () => ({ status: 200, text: 'short', ...extra }))(
        'a',
        { url: 'https://example.org' },
        check,
      )
    ).details;
    assert.equal(r.complete, false);
    assert.equal(r.sourceTruncated, true);
  }
});
test('article failed status or unknown truncation rejected', async () => {
  for (const d of [
    { status: 403, text: 'Access denied', truncated: false },
    { status: 200, text: 'unknown' },
  ])
    await assert.rejects(pageReader(async () => d)('a', { url: 'https://example.org' }, check));
});
function extractor({ cut = false, last = 3598, status = 'transcript' } = {}) {
  return async (url, current, signal, deps) => {
    current();
    const offset = deps.selection.offset,
      first = offset === 0;
    const text =
      'PUBLIC SOURCE\n' +
      JSON.stringify({ title: 'Synthetic talk', duration: 3600 }) +
      '\n' +
      (first
        ? '[0:00] Start of talk\n[30:00] Middle'
        : '[59:' + String(last % 60).padStart(2, '0') + '] End of talk');
    return {
      content: [{ type: 'text', text }],
      details: {
        url,
        status,
        source: 'captions',
        truncated: cut,
        offset,
        nextOffset: first ? 20000 : null,
        totalCharacters: 40000,
        characterCount: 20000,
      },
    };
  };
}
test('full video requires all sequential pages and end timeline', async () => {
  const read = videoReader(extractor()),
    first = (await read('a', { url: 'https://www.youtube.com/watch?v=abcdefghijk' }, check)).details;
  assert.equal(first.complete, false);
  await assert.rejects(read('b', { token: first.token, offset: first.nextOffset }, check));
  await assert.rejects(read('a', { token: first.token, offset: first.nextOffset + 1 }, check));
  const end = (await read('a', { token: first.token, offset: first.nextOffset }, check)).details;
  assert.equal(end.complete, true);
  assert.equal(end.completeText, true);
  assert.equal(end.timelineCovered, true);
  assert.equal(end.firstTimestampSeconds, 0);
  assert.equal(end.lastTimestampSeconds, 3598);
});
test('video clipped source and metadata cannot become complete speech', async () => {
  const read = videoReader(extractor({ cut: true }));
  let r = (await read('a', { url: 'https://www.youtube.com/watch?v=abcdefghijk' }, check)).details;
  r = (await read('a', { token: r.token, offset: r.nextOffset }, check)).details;
  assert.equal(r.complete, false);
  await assert.rejects(
    videoReader(extractor({ status: 'metadata_only' }))(
      'a',
      { url: 'https://www.youtube.com/watch?v=abcdefghijk' },
      check,
    ),
    /Metadata/,
  );
});
test('unknown timeline remains explicitly incomplete', async () => {
  const read = videoReader(async () => ({
    content: [{ type: 'text', text: 'words without timestamps' }],
    details: {
      status: 'transcript',
      offset: 0,
      nextOffset: null,
      truncated: false,
      totalCharacters: 24,
      characterCount: 24,
    },
  }));
  const r = (await read('a', { url: 'https://www.youtube.com/watch?v=abcdefghijk' }, check)).details;
  assert.equal(r.completeText, true);
  assert.equal(r.timelineCovered, false);
  assert.equal(r.complete, false);
});
test('open group policies denied', () => {
  const c = cfg();
  c.channels.whatsapp.groupPolicy = 'open';
  assert.equal(route(c, ctx()), undefined);
  delete c.channels.whatsapp.groups[room];
  c.channels.whatsapp.groups['*'] = {};
  assert.equal(route(c, ctx()), undefined);
});
test('hot reload uses validated pluginConfig before the host config snapshot updates', async () => {
  const { register } = await import('./index.mjs');
  const current = cfg(),
    old = cfg();
  delete old.plugins.entries[pluginId];
  const factories = [];
  register({
    config: old,
    pluginConfig: current.plugins.entries[pluginId].config,
    on() {},
    registerTool(f) {
      factories.push(f);
    },
  });
  assert.equal(factories.length, 3);
  for (const f of factories) assert.ok(f.create(ctx()));
});

test('no peers, missing mentions, multiple accounts or wildcards', () => {
  for (const patch of [
    { accounts: { default: {} } },
    { groupAllowFrom: ['*'] },
    { groups: { [room]: { requireMention: false } } },
    { groups: { '*': {} } },
  ]) {
    const c = cfg();
    Object.assign(c.channels.whatsapp, patch);
    assert.equal(route(c, ctx()), undefined);
  }
  assert.equal(route(cfg(), { ...ctx(), inputProvenance: { kind: 'inter_session' } }), undefined);
  assert.equal(route(cfg(), { ...ctx(), requesterSenderId: '+44444444444' }), undefined);
});
test('network adapters deny stale URLs, missing YouTube approval, audio and absent web_fetch', async () => {
  const { register } = await import('./index.mjs'),
    api = {
      config: cfg(),
      on() {},
      registerTool(f, { name }) {
        this[name] = f.create(ctx());
      },
    };
  register(api);
  const url = 'https://youtu.be/abcdefghijk';
  await assert.rejects(api.read_youtube_episode.execute('video', { url }), /Current user URL/);
  await assert.rejects(api.read_youtube_episode.execute('video', { url, transcribe: true }), /Unsupported/);
  await assert.rejects(
    api.read_public_article.execute('article', { url: 'https://example.org' }),
    /web_fetch/,
  );
  api.registerTool = function (f, { name }) {
    this[name] = f.create({ ...ctx(), resolveUserMessageExcerpt: (s) => s });
  };
  register(api);
  await assert.rejects(api.read_youtube_episode.execute('video', { url }), /authorised/);
});
test('the sibling YouTube renderer preserves sequential caption coverage', async () => {
  const { renderTranscript } = await import('../youtube-reader/youtube.mjs');
  const url = 'https://youtu.be/abcdefghijk',
    record = {
      info: { title: 'Synthetic talk', duration: 3600 },
      text: '[00:00] Start\n' + 'a'.repeat(22000) + '\n[59:58] End',
      details: { source: 'captions', url, timestampsAvailable: true, status: 'transcript', truncated: false },
    };
  const read = videoReader(async (u, check, signal, { selection }) => renderTranscript(record, selection));
  let result = (await read('scope', { url }, check)).details;
  assert.equal(result.complete, false);
  while (result.nextOffset !== null)
    result = (await read('scope', { token: result.token, offset: result.nextOffset }, check)).details;
  assert.equal(result.complete, true);
  assert.equal(result.lastTimestampSeconds, 3598);
});
test('a page that claims a gap cannot complete the video', async () => {
  const read = videoReader(async (...args) => {
    const v = await extractor()(...args);
    v.details.characterCount--;
    return v;
  });
  await assert.rejects(read('a', { url: 'https://youtu.be/abcdefghijk' }, check), /coverage gap/);
});

test('a same-length replacement cannot finish an earlier episode', async () => {
  const read = videoReader(async (...args) => {
    const page = await extractor()(...args);
    page.details.revision = page.details.offset === 0 ? 'first' : 'different';
    return page;
  });
  const first = (await read('a', { url: 'https://youtu.be/abcdefghijk' }, check)).details;
  await assert.rejects(read('a', { token: first.token, offset: first.nextOffset }, check), /changed/);
});
