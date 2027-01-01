import { createHash } from 'node:crypto';
export const pluginId = 'scoped-content-readers';
export const tools = ['read_whatsapp_attachment', 'read_public_article', 'read_youtube_episode'];
export const hash = (x) => createHash('sha256').update(x).digest('hex');
const dest = (x) => String(x ?? '').replace(/^whatsapp:(?:group:|direct:)?/, '');
const exact = (xs, v) => Array.isArray(xs) && xs.length === 1 && xs[0] === v;
const same = (a, b) => (a === undefined ? b : b === undefined || a === b ? a : undefined);
export function received(e, c) {
  const key = same(c.sessionKey, e.sessionKey);
  const id = same(c.conversationId, e.conversationId);
  const account = same(c.accountId, e.accountId);
  return {
    agentId: same(c.agentId, key?.split(':')[1]),
    sessionKey: key,
    messageChannel: c.channelId,
    agentAccountId: account,
    nativeChannelId: id,
    requesterSenderId: same(c.senderId, e.senderId),
    deliveryContext: { channel: c.channelId, to: id, accountId: account },
  };
}
export function route(cfg, ctx) {
  const p = cfg.plugins?.entries?.[pluginId],
    w = cfg.channels?.whatsapp,
    a = cfg.agents?.entries?.[ctx.agentId];
  const sender = ctx.requesterSenderId,
    d = ctx.deliveryContext,
    agent = ctx.agentId;
  if (
    p?.enabled !== true ||
    !a ||
    a.enabled === false ||
    w?.enabled !== true ||
    w.selfChatMode !== false ||
    Object.keys(w.accounts ?? {}).length ||
    ctx.backgroundRun ||
    ctx.memoryFlush ||
    ctx.oneShotCliRun ||
    (ctx.inputProvenance && ctx.inputProvenance.kind !== 'external_user') ||
    ctx.messageChannel !== 'whatsapp' ||
    d?.channel !== 'whatsapp' ||
    ctx.agentAccountId !== 'default' ||
    d.accountId !== 'default' ||
    (ctx.accountId != null && ctx.accountId !== 'default') ||
    typeof sender !== 'string' ||
    !/^\+[1-9]\d{7,14}$/.test(sender) ||
    !exact(w.allowFrom, sender) ||
    w.dmPolicy !== 'allowlist' ||
    Object.hasOwn(w.groups ?? {}, '*')
  )
    return;
  const id = dest(ctx.nativeChannelId),
    owner = agent === 'owner',
    kind = owner ? 'direct' : 'group';
  if (!id || dest(d.to) !== id) return;
  const grants = (p.config?.routes ?? []).filter((r) => r.agentId === agent || r.peer === id);
  const r = grants[0];
  if (
    grants.length !== 1 ||
    r.accountId !== 'default' ||
    r.kind !== kind ||
    r.peer !== id ||
    r.agentId !== agent
  )
    return;
  const prefix = 'agent:' + agent + ':whatsapp:',
    suffix = kind + ':' + id;
  if (![prefix + suffix, prefix + 'default:' + suffix].includes(ctx.sessionKey)) return;
  const bindings = (cfg.bindings ?? []).filter((b) => b.agentId === agent || b.match?.peer?.id === id);
  const b = bindings[0]?.match;
  if (
    bindings.length !== 1 ||
    bindings[0].agentId !== agent ||
    b?.channel !== 'whatsapp' ||
    b.accountId !== 'default' ||
    b.peer?.kind !== kind ||
    b.peer.id !== id
  )
    return;
  const audience = ctx.memoryAudience;
  if (audience && (audience.agentId !== agent || typeof ctx.assertMemoryAudienceCurrent !== 'function'))
    return;
  if (owner) {
    if (r.tier !== 'T1' || sender !== id || (audience && audience.kind !== 'owner-private')) return;
  } else {
    const g = w.groups?.[id];
    if (
      !/^group-[a-z][a-z0-9-]{0,39}$/.test(agent) ||
      !/^\d{5,30}(?:-\d{5,30})?@g\.us$/.test(id) ||
      !['T2', 'T2A', 'T3'].includes(r.tier) ||
      w.groupPolicy !== 'allowlist' ||
      !exact(w.groupAllowFrom, sender) ||
      g?.requireMention !== true ||
      g.enabled === false ||
      (g.groupPolicy && g.groupPolicy !== 'allowlist') ||
      [g.allowFrom, g.groupAllowFrom].some((xs) => xs != null && !exact(xs, sender)) ||
      (audience &&
        (audience.kind !== 'conversation' ||
          audience.sessionKey !== ctx.sessionKey ||
          !ctx.sessionId ||
          audience.sessionId !== ctx.sessionId))
    )
      return;
  }
  return { ...r, key: hash(JSON.stringify([agent, ctx.sessionKey, sender, r.tier])) };
}
export function guard(api, ctx, signal) {
  signal?.throwIfAborted();
  ctx.assertInvocationCurrent();
  ctx.assertMemoryAudienceCurrent?.();
  const cfg = ctx.getRuntimeConfig(),
    r = route(cfg, ctx);
  if (!r || (r.kind === 'direct' && ctx.senderIsOwner !== true))
    throw Error('This reader requires its registered WhatsApp conversation.');
  return { cfg, ...r };
}
export function articleAllowed(cfg, ctx) {
  const a = cfg.agents.entries[ctx.agentId],
    w = cfg.channels.whatsapp,
    g = w.groups?.[dest(ctx.nativeChannelId)];
  const host = cfg.tools;
  if (
    !a.tools?.allow?.includes('web_fetch') ||
    host?.web?.fetch?.enabled !== true ||
    g?.toolsBySender ||
    a.tools.byProvider ||
    host.byProvider
  )
    return false;
  return [host, host.sandbox?.tools, a.tools, a.tools.sandbox?.tools, g?.tools].every(
    (p) =>
      (!p?.allow || p.allow.includes('web_fetch')) &&
      !(p?.deny ?? []).some((t) => ['*', 'web_fetch', 'group:web'].includes(t)),
  );
}
