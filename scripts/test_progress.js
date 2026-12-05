#!/usr/bin/env node
/* Progress rules: no library, no browser. node scripts/test_progress.js */
var assert = require('assert');
var progress = require('../assets/progress.js');

function ids(list) {
  var out = [];
  for (var i = 0; i < list.length; i++) out.push({ id: list[i], title: list[i], url: '/' + list[i], where: 'page' });
  return out;
}

function eq(actual, expected, label) {
  assert.strictEqual(actual, expected, label + ': ' + actual + ' !== ' + expected);
}

var parts = ids(['p4', 'p4.5', 'p5', 'p6']);
eq(progress.decide(parts, '', 'p5').action, 'advance', 'no cookie starts at the opened chapter');
eq(progress.decide(parts, null, 'p4').action, 'advance', 'missing track advances');
eq(progress.decide(parts, 'p4', 'p4.5').action, 'advance', 'next chapter, including 4.5, advances');
eq(progress.decide(parts, 'p4.5', 'p5').action, 'advance', 'the chapter after 4.5 advances');
eq(progress.decide(parts, 'p5', 'p5').action, 'noop', 'the tracked chapter stays put');
eq(progress.decide(parts, 'p5', 'p4').action, 'prompt', 'backtracking prompts');
eq(progress.decide(parts, 'p4', 'p5').action, 'prompt', 'skipping more than one step prompts');
eq(progress.decide(parts, 'p4', 'p6').action, 'prompt', 'a longer skip prompts');
eq(progress.decide(parts, 'gone', 'p6').action, 'advance', 'a stale id is treated as no progress');
eq(progress.decide(parts, 'p4', 'missing').action, 'noop', 'an unknown chapter does not write');
eq(progress.decide([], 'p4', 'p5').action, 'noop', 'an empty catalog does not write');

var before = ids(['a', 'b', 'c']);
var after = ids(['a', 'b', 'x', 'c']);
eq(progress.decide(before, 'b', 'c').action, 'advance', 'before a new chapter, the old next still advances');
eq(progress.decide(after, 'b', 'x').action, 'advance', 'a newly inserted next chapter advances');
eq(progress.decide(after, 'b', 'c').action, 'prompt', 'the old next becomes a skip once a chapter is inserted');

var header = progress.cookieHeader('malfoid-read', {
  'silver-and-mud': 'p4.5',
  'love-at-second-sight': 'a2119462137324023808',
  flirt: 'y4c12'
}, '/malfoid-reader/', 63072000);
assert.ok(header.indexOf('Path=/malfoid-reader/;') !== -1, 'cookie path');
assert.ok(header.indexOf('SameSite=Lax') !== -1, 'SameSite');
assert.ok(header.indexOf('Max-Age=63072000') !== -1, 'two year Max-Age');
assert.ok(header.indexOf(';') === header.indexOf('; Path='), 'value itself has no raw semicolon');
var raw = header.slice('malfoid-read='.length, header.indexOf('; Path='));
var store = progress.decodeStore(raw);
eq(store['silver-and-mud'], 'p4.5', 'roundtrip part 4.5');
eq(store.flirt, 'y4c12', 'roundtrip flirt');
eq(store['love-at-second-sight'], 'a2119462137324023808', 'roundtrip article id');
eq(Object.keys(progress.decodeStore('%7B')).length, 0, 'broken json is ignored');
eq(Object.keys(progress.decodeStore(encodeURIComponent('[]'))).length, 0, 'an array cookie is ignored');
eq(Object.keys(progress.decodeStore(encodeURIComponent('{"x":""}'))).length, 0, 'an empty id is ignored');

var external = [{ id: 'c1', title: 'Chapter 1', url: 'https://x.com/i/article/1', where: 'external' },
  { id: 'c2', title: 'Chapter 2', url: 'https://x.com/i/article/2', where: 'external' },
  { id: 'c3', title: 'Chapter 3', url: 'https://x.com/i/article/3', where: 'external' }];
eq(progress.decide(external, 'c1', 'c2').action, 'advance', 'external next chapter advances');
eq(progress.decide(external, 'c3', 'c1').action, 'prompt', 'external backtrack prompts');
eq(progress.decide(external, 'c1', 'c3').action, 'prompt', 'external skip prompts');

console.log('progress logic ok');
