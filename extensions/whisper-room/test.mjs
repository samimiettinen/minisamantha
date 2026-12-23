import assert from 'node:assert/strict';
import test from 'node:test';
import fs from 'node:fs';
import path from 'node:path';
import os from 'node:os';
import { id, allowed, localFile, register } from './room.mjs';

const room = '111111111111111111@g.us';
const agent = 'group-demo';
const owner = '+15555550100';
const key = 'agent:' + agent + ':whatsapp:group:' + room;
function fixture() {
  return {
    plugins: { entries: { [id]: { enabled: true, config: { agent, room } } } },
    channels: { whatsapp: { enabled: true, selfChatMode: false, groupPolicy: 'allowlist',
      groups: { [room]: { requireMention: true } }, allowFrom: [owner], groupAllowFrom: [owner] } },
    bindings: [{ agentId: agent, match: { channel: 'whatsapp', accountId: 'default',
      peer: { kind: 'group', id: room } } }],
  };
}

test('one active, mention-gated, private grant', () => {
  const grant = cfg => allowed(cfg, 'whatsapp', 'default', key, room, agent);
  assert.equal(grant(fixture()), true);
  for (const change of [
    c => { c.channels.whatsapp.groups[room].requireMention = false; },
    c => { c.channels.whatsapp.groups['*'] = {}; },
    c => c.bindings.push(c.bindings[0]),
    c => { c.plugins.entries[id].enabled = false; },
    c => { c.channels.whatsapp.groupAllowFrom = ['*']; },
    c => { c.bindings[0].agentId = 'owner'; },
  ]) {
    const cfg = fixture();
    change(cfg);
    assert.equal(grant(cfg), false);
  }
  assert.equal(allowed(fixture(), 'whatsapp', 'default', key + ':other', room, agent), false);
  assert.equal(allowed(fixture(), 'whatsapp', 'other', key, room, agent), false);
});

test('reject indirect links, files outside inbound and stale file stamps', t => {
  const dir = fs.realpathSync(fs.mkdtempSync(path.join(os.tmpdir(), 'review-')));
  t.after(() => fs.rmSync(dir, { recursive: true, force: true }));
  const file = path.join(dir, 'clip.ogg');
  fs.writeFileSync(file, 'data');
  const before = localFile('media://inbound/clip.ogg', dir);
  assert.equal(before.p, file);
  fs.appendFileSync(file, 'changed');
  assert.notEqual(localFile(file, dir).stamp, before.stamp);
  fs.symlinkSync(file, path.join(dir, 'link'));
  for (const p of ['https://example.org/a', 'media://inbound/../file', path.join(dir, 'link'), 'clip.ogg']) {
    assert.equal(localFile(p, dir), undefined);
  }
});

test('optional tool rejects peer, background, stale grants and arbitrary paths', async () => {
  let factory;
  const cfg = fixture();
  register({config: cfg, on() {}, registerTool(f, opts) { factory = f; assert.ok(opts.optional); }});
  const ctx = {
    senderIsOwner: true, requesterSenderId: owner, agentId: agent, nativeChannelId: room,
    sessionKey: key, messageChannel: 'whatsapp', agentAccountId: 'default',
    deliveryContext: {channel: 'whatsapp', accountId: 'default', to: room},
    getRuntimeConfig: () => cfg, assertInvocationCurrent() {},
  };
  const exec = factory.create(ctx).execute;
  assert.equal((await exec('call', {})).content[0].text, '[]');
  await assert.rejects(exec('call', {path: 'file.ogg'}));
  for (const overrides of [{senderIsOwner: false}, {backgroundRun: true}, {inputProvenance: {kind: 'inter_session'}},
                         {requesterSenderId: '+15555550101'}, {nativeChannelId: 'other'}]) {
    await assert.rejects(factory.create({...ctx, ...overrides}).execute('call', {}));
  }
  cfg.plugins.entries[id].enabled = false;
  await assert.rejects(exec('call', {}));
});

test('in-memory IDs are scoped, bounded and rechecked against the file on disk', async t => {
  const temp = fs.realpathSync(fs.mkdtempSync(path.join(os.tmpdir(), 'whisper-')));
  t.after(() => fs.rmSync(temp, { recursive: true, force: true }));
  const previous = process.env.HOME;
  let plugin;
  try {
    process.env.HOME = temp;
    plugin = await import('./room.mjs?isolated-fixture');
  } finally {
    if (previous === undefined) delete process.env.HOME;
    else process.env.HOME = previous;
  }
  const store = path.join(temp, '.openclaw-minisamantha/media/inbound');
  fs.mkdirSync(store, { recursive: true });
  const cfg = fixture();
  let receive, factory;
  plugin.register({
    config: cfg,
    on(name, fn) { assert.equal(name, 'message_received'); receive = fn; },
    registerTool(f) { factory = f; },
  });
  const exec = factory.create({
    senderIsOwner: true, requesterSenderId: owner, agentId: agent, nativeChannelId: room,
    sessionKey: key, messageChannel: 'whatsapp', agentAccountId: 'default',
    deliveryContext: {channel: 'whatsapp', accountId: 'default', to: room},
    getRuntimeConfig: () => cfg, assertInvocationCurrent() {},
  }).execute;
  const source = {channelId: 'whatsapp', accountId: 'default', sessionKey: key, conversationId: room};
  const list = async () => JSON.parse((await exec('call', {})).content[0].text);
  for (let n = 0; n < 21; n++) {
    const file = path.join(store, n + '.ogg');
    fs.writeFileSync(file, 'fixture');
    const event = {media: [{path: file, contentType: 'audio/ogg'}]};
    if (!n) {
      receive(event, {...source, conversationId: 'other'});
      receive({...event, metadata: {mediaRemoteHost: true}}, source);
      assert.deepEqual(await list(), []);
    }
    receive(event, source);
    receive(event, source);
  }
  const rows = await list();
  assert.equal(rows.length, 20);
  assert.deepEqual(Object.keys(rows[0]), ['id', 'type', 'received']);
  assert.match(rows[19].id, /^[a-f0-9]{24}$/);
  fs.appendFileSync(path.join(store, '20.ogg'), 'changed');
  await assert.rejects(exec('call', {id: rows[19].id}), /expired/);
  const old = Date.now;
  try {
    Date.now = () => old() + 86400001;
    assert.deepEqual(await list(), []);
  } finally {
    Date.now = old;
  }
});
