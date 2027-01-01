// Optional local inspection. Pass a reviewed, installed @earendil-works/pi-ai directory.
// No credentials, real requests, external servers, user messages or model turns.
import { readFileSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { pathToFileURL } from 'node:url';
import assert from 'node:assert/strict';
import { createTool as youtube } from '../extensions/youtube-reader/youtube.mjs';
import { createTool as archive } from '../extensions/neuvottelija-reader/reader.mjs';

const root = resolve(process.argv[2] ?? '');
const json = (name) => JSON.parse(readFileSync(join(root, name), 'utf8'));
const pkg = json('package.json');
assert.equal(pkg.name, '@earendil-works/pi-ai');
assert.equal(pkg.version, '1.10.0', 'Review the provider interface before changing versions.');
const tools = [youtube({}), archive({})].map(({ name, description, parameters }) => ({
  name,
  description,
  parameters,
}));
const url = 'https://www.youtube.com/watch?v=abcdefghijk';
const call = { type: 'toolCall', id: 'call_test', name: 'summarize_youtube', arguments: { url, offset: 0 } };
const text = 'YOUTUBE_PAGE {"status":"transcript","offset":0,"nextOffset":20000}';
let sends = 0;
const block = () => {
  sends++;
  throw Error('Network disabled');
};
globalThis.fetch = block;

for (const [provider, id] of [
  ['anthropic', 'claude-opus-5-5'],
  ['openai', 'gpt-6.1-sol'],
]) {
  const model = Object.values(json('dist/providers/data/' + provider + '.json'))
    .flatMap(Object.values)
    .find((m) => m.id === id);
  assert.ok(model);
  assert.ok(['anthropic-messages', 'openai-responses'].includes(model.api));
  const { streamSimple } = await import(pathToFileURL(join(root, 'dist/api/' + model.api + '.js')));
  const context = {
    messages: [
      { role: 'system', content: 'Use the supplied tools.', toolsAdded: tools, timestamp: 0 },
      { role: 'user', content: 'Tiivistä ' + url, timestamp: 1 },
      {
        role: 'assistant',
        content: [call],
        api: model.api,
        provider,
        model: id,
        usage: { input: 1, output: 1, totalTokens: 2, cacheRead: 0, cacheWrite: 0 },
        stopReason: 'toolUse',
        timestamp: 2,
      },
      {
        role: 'toolResult',
        toolCallId: call.id,
        toolName: call.name,
        content: [{ type: 'text', text }],
        isError: false,
        timestamp: 3,
      },
    ],
  };
  let body;
  const output = await streamSimple({ ...model, baseUrl: 'https://example.invalid' }, context, {
    apiKey: 'offline',
    reasoning: 'medium',
    fetch: block,
    env: {},
    onPayload(value) {
      body = value;
      throw Error('End of offline check');
    },
  }).result();
  assert.ok(body, output.errorMessage);
  assert.equal(sends, 0);
  assert.equal(body.model, id);
  const claude = provider === 'anthropic';
  assert.equal(
    (claude
      ? (body.messages.findLast((m) => m.output_config)?.output_config ?? body.output_config)
      : body.reasoning
    )?.effort,
    'medium',
  );
  for (const tool of tools) {
    const definitions =
      body.tools ?? body.input.flatMap((x) => (x.type === 'additional_tools' ? x.tools : []));
    const definition = definitions.find((x) => x.name === tool.name);
    assert.ok(definition);
    const schema = claude ? definition.input_schema : definition.parameters;
    assert.equal(schema.type, 'object');
    assert.deepEqual(schema.required, tool.parameters.required);
    assert.deepEqual(Object.keys(schema.properties), Object.keys(tool.parameters.properties));
    assert.equal(schema.additionalProperties, false);
  }
  const blocks = claude ? body.messages.flatMap((m) => m.content) : body.input;
  const result = blocks.find((b) => b.type === (claude ? 'tool_result' : 'function_call_output'));
  assert.ok(result);
  assert.equal(claude ? result.tool_use_id : result.call_id, call.id);
  assert.ok(JSON.stringify(result).includes('nextOffset'));
  console.log(id, 'medium: both definitions and YouTube tool result serialized. No inference.');
}
