import test from 'node:test';
import assert from 'node:assert/strict';
import { createTool, normalizeYouTubeUrl, parseWebCaptions } from './youtube.mjs';

const url = 'https://www.youtube.com/watch?v=abcdefghijk';
const ctx = {agentId:'owner', senderIsOwner:true, sessionKey:'agent:owner:test:direct:owner', assertInvocationCurrent() {}};
const captions = {url, content:'a'.repeat(21000)+' needle', transcriptCharacters:21007, transcriptSource:'captionTracks'};

test('Only a private owner invocation can retrieve captions', async () => {
  for (const change of [{agentId:'unbound'}, {senderIsOwner:false}, {sessionKey:'agent:owner:group:test'}]) {
    const tool = createTool({...ctx, ...change}, {run:assert.fail});
    await assert.rejects(tool.execute('test', {url}), /Private owner session/);
  }
  assert.throws(() => normalizeYouTubeUrl('https://youtube.com.example.org/watch?v=abcdefghijk'));
});
test('Caption evidence, paging and topic retrieval', async () => {
  const tool = createTool(ctx, {run:async () => ({stdout:JSON.stringify({extracted:captions})})});
  const first = await tool.execute('test', {url});
  assert.equal(first.details.nextOffset, 20000);
  const last = await tool.execute('test', {url, offset:first.details.nextOffset});
  assert.equal(last.details.nextOffset, null);
  const topic = await tool.execute('test', {url,query:'needle'});
  assert.equal(topic.details.matchOffset, 21001);
  assert.equal(parseWebCaptions(JSON.stringify({extracted:{url,content:'description'}}),url),null);
});
