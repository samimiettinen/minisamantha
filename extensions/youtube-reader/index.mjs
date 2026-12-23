import { definePluginEntry } from 'openclaw/plugin-sdk/plugin-entry';
import { pluginId } from './access.mjs';
import { createTool } from './youtube.mjs';

export default definePluginEntry({
  id: pluginId,
  name: 'YouTube caption reader',
  description:
    'Read public captions in approved conversations. Optional local speech fallback for the owner.',
  register(api) {
    api.registerTool(
      { contextVersion: 2, create: (ctx) => createTool(ctx) },
      { name: 'summarize_youtube', optional: true },
    );
  },
});
