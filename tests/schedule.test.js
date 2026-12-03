import test from 'node:test';import assert from 'node:assert/strict';import {makeSchedule,recommend} from '../public/schedule-engine.js';
const opts={brand_id:'b',goal:'g',topics:['a','b'],start:'2026-12-04',days:7,freq:3,time:'18:00',selected:['YouTube Shorts','Instagram Reels']};
test('7 days and 2 channels',()=>{const r=makeSchedule(opts);assert.equal(r.length,6);assert.deepEqual([...new Set(r.map(x=>x.scheduled_date))],['2026-12-04','2026-12-06','2026-12-08']);assert.equal(r[0].topic,r[1].topic)});
test('30 days',()=>assert.equal(makeSchedule({...opts,days:30}).length,26));
test('daily crossing year',()=>assert.equal(makeSchedule({...opts,start:'2026-12-29',freq:7})[6].scheduled_date,'2027-01-01'));
test('invalid dates and times',()=>{for(const x of [{start:'2026-02-30'},{time:'25:00'},{freq:0},{days:8},{selected:[]},{topics:[]}])assert.throws(()=>makeSchedule({...opts,...x}))});
test('deduplicate channels',()=>assert.equal(makeSchedule({...opts,selected:['YouTube Shorts','YouTube Shorts']}).length,3));
test('recommendation opt-in',()=>assert.equal(recommend({name:'AI PICKSTER'}).auto_prepare,false));
