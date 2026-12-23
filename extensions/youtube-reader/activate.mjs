// Run as the gateway's standard user after installing the two caption binaries.
import { execFileSync } from 'node:child_process';
import { readFileSync, copyFileSync, chmodSync, constants, lstatSync } from 'node:fs';
import { homedir } from 'node:os';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const [profile] = process.argv.slice(2);
if (!profile || !/^[a-z][a-z0-9-]*$/.test(profile)) throw Error('Supply the named owner profile');
const dir = dirname(fileURLToPath(import.meta.url));
if (process.env.OPENCLAW_CONFIG_PATH || process.env.OPENCLAW_STATE_DIR || process.env.OPENCLAW_HOME)
  throw Error('Remove path overrides or review the custom deployment manually.');
const config = join(homedir(), '.openclaw-' + profile, 'openclaw.json');
const read = () => {
  const st = lstatSync(config);
  if (!st.isFile() || st.uid !== process.getuid() || st.nlink !== 1 || st.mode & 0o077)
    throw Error('Use the private config owned by the service user.');
  return JSON.parse(readFileSync(config, 'utf8'));
};
const oc = (...args) => execFileSync('openclaw', ['--profile', profile, ...args], { stdio: 'inherit' });
const id = 'minisamantha-youtube-reader';
const tool = 'summarize_youtube';
const add = (list, value) => [...new Set([...list, value])];

function settings(c) {
  const owner = c.agents.entries.owner;
  const w = c.channels.whatsapp;
  const current = c.plugins?.entries?.[id]?.config;
  if (
    current?.ownerAudio ||
    current?.rooms?.length ||
    w.enabled !== true ||
    w.dmPolicy !== 'allowlist' ||
    w.allowFrom?.length !== 1 ||
    !/^\+[1-9][0-9]{7,14}$/.test(w.allowFrom[0]) ||
    w.groupPolicy !== 'disabled' ||
    w.selfChatMode !== false ||
    Object.keys(w.accounts || {}).length ||
    !c.agents.entries.unbound.tools.deny.includes('*')
  )
    throw Error('Review owner-only channel policy');
  const limits = [c.tools.allow, c.tools.sandbox.tools.allow, owner.tools.allow];
  if (
    limits.some(
      (a) => !Array.isArray(a) || !a.includes('read') || a.some((x) => !['read', tool].includes(x)),
    )
  ) {
    throw Error('Review custom tool policy before enabling the reader');
  }
  const pairs = [
    ['tools.allow', add(limits[0], tool)],
    ['tools.sandbox.tools.allow', add(limits[1], tool)],
    ['agents.entries.owner.tools.allow', add(limits[2], tool)],
    ['agents.entries.owner.skills', add(owner.skills || [], 'youtube-transcript')],
    ['tools.deny', c.tools.deny.filter((x) => x !== 'group:plugins')],
    ['plugins.entries.' + id + '.enabled', true],
    ['messages.ackReaction', '📌'],
    ['messages.ackReactionScope', 'direct'],
    ['messages.statusReactions.enabled', false],
    ['channels.whatsapp.reactionLevel', 'ack'],
  ];
  if (Array.isArray(c.plugins?.allow)) pairs.push(['plugins.allow', add(c.plugins.allow, id)]);
  return pairs.map(([path, value]) => ({ path, value }));
}

const dry = (changes) => oc('config', 'set', '--batch-json', JSON.stringify(changes), '--dry-run');
dry(settings(read()).filter((c) => !c.path.startsWith('plugins.entries.')));
const backup = config + '.before-youtube-' + Date.now();
copyFileSync(config, backup, constants.COPYFILE_EXCL);
chmodSync(backup, 0o600);
console.log('Config backup:', backup);
oc('plugins', 'install', '--link', '--force', '--accept-capabilities', dir);
const changes = settings(read()); // Installation may have updated plugin admission.
dry(changes);
oc('config', 'set', '--batch-json', JSON.stringify(changes));
oc('config', 'validate');
oc('plugins', 'inspect', id, '--runtime');
