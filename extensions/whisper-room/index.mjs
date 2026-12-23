import { definePluginEntry } from 'openclaw/plugin-sdk/plugin-entry';
import { id, register } from './room.mjs';

export default definePluginEntry({ id, name: 'Local Whisper room clips', register });
