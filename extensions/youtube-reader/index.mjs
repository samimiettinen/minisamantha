import { definePluginEntry } from 'openclaw/plugin-sdk/plugin-entry';
import { createTool } from './youtube.mjs';

export default definePluginEntry({
  id:'minisamantha-youtube-reader', name:'YouTube caption reader',
  description:'Public YouTube metadata and caption reader; scoped yt-dlp without generic shell approval changes.',
  register(api) {
    api.registerTool({contextVersion:2, create:ctx => createTool(ctx)},
      {name:'summarize_youtube', optional:true});
  },
});
