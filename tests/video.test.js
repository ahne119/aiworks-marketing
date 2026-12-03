import test from 'node:test';import assert from 'node:assert/strict';import {extractScenes,timeline,srt,formatFor} from '../public/video-engine.js';import {draft,seed} from '../public/engine.js';
test('existing plan import',()=>{const a=extractScenes(draft(seed,'YouTube Shorts','경기 통계','인지도'));assert.equal(a.length,4);assert.equal(a.reduce((n,x)=>n+x.duration,0),30)});
test('timeline contiguous and exact duration',()=>{const a=timeline(['가','나다','라마바'],30);assert.equal(a[0].start,0);assert.equal(a[1].start,a[0].end);assert.equal(a[2].end,30)});
test('reject invalid durations and blank scenes',()=>{assert.throws(()=>timeline(['a'],181));assert.throws(()=>timeline([''],30));assert.throws(()=>timeline(['a'.repeat(241)],30))});
test('SRT formatting',()=>{assert.match(srt(timeline(['안녕'],61.123)),/00:00:00,000 --> 00:01:01,123/)});
test('codec preference and fallback',()=>{assert.equal(formatFor(x=>x==='video/mp4'),'video/mp4');assert.equal(formatFor(x=>x==='video/webm'),'video/webm');assert.equal(formatFor(()=>false),'')});
