import {test} from 'node:test';import assert from 'node:assert/strict';import {draft,tracking,channels,seed} from '../public/engine.js';import {onRequestGet as config} from '../functions/api/config.js';import {onRequestGet as health} from '../functions/api/health.js';
for(const ch of channels)test('draft '+ch,()=>{const x=draft(seed,ch,'기록 읽기','교육',30);assert.match(x,/기록 읽기/);assert.match(x,/utm_source=/);assert.match(x,/규칙 기반/)});
test('UTM preserves query and hash',()=>{const u=new URL(tracking('https://example.com/?lang=ko&utm_source=old#foo',channels[0],'한글','주제'));assert.equal(u.searchParams.get('lang'),'ko');assert.deepEqual(u.searchParams.getAll('utm_source'),['youtube']);assert.equal(u.hash,'#foo')});
test('reject unsafe URL',()=>assert.throws(()=>tracking('javascript:alert(1)',channels[0],'','')));
test('duration validation',()=>assert.throws(()=>draft(seed,channels[0],'x','',12)));
test('config refuses secrets',async()=>assert.deepEqual(await config({env:{SUPABASE_URL:'https://abc.supabase.co',SUPABASE_PUBLISHABLE_KEY:'sb_secret_x'}}).json(),{configured:false}));
test('config public key',async()=>assert.equal((await config({env:{SUPABASE_URL:'https://abc.supabase.co',SUPABASE_PUBLISHABLE_KEY:'sb_publishable_test'}}).json()).configured,true));
test('health',async()=>assert.equal((await health().json()).status,'ok'));
