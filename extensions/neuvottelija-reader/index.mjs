import { definePluginEntry } from 'openclaw/plugin-sdk/plugin-entry';
import { createTool, pluginId, toolName } from './reader.mjs';

export default definePluginEntry({
  id: pluginId,
  name: 'Neuvottelija public archive',
  description: 'Read published material on a current owner request.',
  register(api) {
    api.registerTool(
      { contextVersion: 2, create: (ctx) => (ctx.agentId === 'owner' ? createTool(ctx) : null) },
      { name: toolName, optional: true },
    );
  },
});
