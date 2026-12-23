// Trusted tool context v2 only. Never accept routing data in a model argument.
export const pluginId = 'minisamantha-youtube-reader';
const roomId = /^\d{5,30}(?:-\d{5,30})?@g\.us$/;
const human = /^\+[1-9]\d{7,14}$/;
const exact = (list, value) => Array.isArray(list) && list.length === 1 && list[0] === value;
const destination = (value) => String(value ?? '').replace(/^whatsapp:(?:group:|direct:)?/, '');

export function access(ctx, rawUrl, audio = false) {
  const deny = () => {
    throw new Error('An authorised, current WhatsApp video request is required.');
  };
  if (
    !ctx ||
    ctx.backgroundRun ||
    ctx.memoryFlush ||
    ctx.oneShotCliRun ||
    (ctx.inputProvenance && ctx.inputProvenance.kind !== 'external_user') ||
    typeof ctx.assertInvocationCurrent !== 'function' ||
    typeof ctx.getRuntimeConfig !== 'function' ||
    ctx.messageChannel !== 'whatsapp' ||
    ctx.agentAccountId !== 'default' ||
    ctx.deliveryContext?.channel !== 'whatsapp' ||
    ctx.deliveryContext.accountId !== 'default' ||
    typeof ctx.requesterSenderId !== 'string' ||
    !human.test(ctx.requesterSenderId)
  )
    deny();

  const cfg = ctx.getRuntimeConfig();
  const entry = cfg?.plugins?.entries?.[pluginId];
  const wa = cfg?.channels?.whatsapp;
  if (
    entry?.enabled !== true ||
    wa?.enabled !== true ||
    wa.selfChatMode !== false ||
    Object.keys(wa.accounts ?? {}).length ||
    !Array.isArray(cfg.bindings)
  )
    deny();

  const agent = ctx.agentId;
  const sender = ctx.requesterSenderId;
  const owner = agent === 'owner';
  const peer = owner ? sender : destination(ctx.nativeChannelId);
  const kind = owner ? 'direct' : 'group';
  const audience = ctx.memoryAudience;
  const key = 'agent:' + agent + ':whatsapp:';
  const suffix = kind + ':' + peer;
  if (
    ![key + suffix, key + 'default:' + suffix].includes(ctx.sessionKey) ||
    destination(ctx.deliveryContext.to) !== peer ||
    (ctx.nativeChannelId != null && destination(ctx.nativeChannelId) !== peer) ||
    (audience && (audience.agentId !== agent || typeof ctx.assertMemoryAudienceCurrent !== 'function'))
  )
    deny();

  const matches = cfg.bindings.filter((b) => b.agentId === agent || b.match?.peer?.id === peer);
  const route = matches[0]?.match;
  if (
    matches.length !== 1 ||
    matches[0].agentId !== agent ||
    route?.channel !== 'whatsapp' ||
    route.accountId !== 'default' ||
    route.peer?.kind !== kind ||
    route.peer.id !== peer
  )
    deny();

  if (owner) {
    if (
      ctx.senderIsOwner !== true ||
      (audience && audience.kind !== 'owner-private') ||
      wa.dmPolicy !== 'allowlist' ||
      !exact(wa.allowFrom, sender) ||
      (audio && entry.config?.ownerAudio !== true)
    )
      deny();
  } else {
    const rooms = entry.config?.rooms;
    if (
      audio ||
      !roomId.test(peer) ||
      !/^group-[a-z][a-z0-9-]{0,39}$/.test(agent) ||
      !Array.isArray(rooms) ||
      !rooms.length ||
      wa.groupPolicy !== 'allowlist' ||
      !Array.isArray(wa.groupAllowFrom) ||
      !wa.groupAllowFrom.every((s) => typeof s === 'string' && human.test(s)) ||
      !wa.groupAllowFrom.includes(sender) ||
      Object.hasOwn(wa.groups ?? {}, '*') ||
      wa.groups?.[peer]?.requireMention !== true ||
      (audience &&
        (audience.kind !== 'conversation' ||
          audience.sessionKey !== ctx.sessionKey ||
          !ctx.sessionId ||
          audience.sessionId !== ctx.sessionId))
    )
      deny();
    const grants = rooms.filter((g) => g.roomId === peer || g.agentId === agent);
    const grant = grants[0];
    if (
      grants.length !== 1 ||
      grant.roomId !== peer ||
      grant.agentId !== agent ||
      !Array.isArray(grant.humans) ||
      !grant.humans.every((h) => typeof h === 'string' && human.test(h)) ||
      !grant.humans.includes(sender)
    )
      deny();
  }
  // An extra source check, never a substitute for verified native-mention ingress.
  if (
    (!owner || audio) &&
    (typeof ctx.resolveUserMessageExcerpt !== 'function' ||
      ctx.resolveUserMessageExcerpt(rawUrl) !== rawUrl)
  )
    deny();
  return JSON.stringify([ctx.sessionKey, sender, ctx.sessionId, audio]);
}
