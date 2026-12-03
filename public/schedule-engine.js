import {channels} from './engine.js';
export function makeSchedule({brand_id,goal,topics,start,days,freq,time,selected}){
 if(!brand_id||!Array.isArray(topics)||!topics.length||topics.length>30||topics.some(t=>!t.trim()||t.length>200)||![7,30].includes(days)||!Number.isInteger(freq)||freq<1||freq>7||!/^([01]\d|2[0-3]):[0-5]\d$/.test(time)||!Array.isArray(selected)||!selected.length||selected.some(c=>!channels.includes(c))||!/^\d{4}-\d{2}-\d{2}$/.test(start))throw Error('전략, 날짜, 채널 및 횟수를 확인하세요.');
 const date=new Date(start+'T00:00:00Z');if(!Number.isFinite(+date)||date.toISOString().slice(0,10)!==start)throw Error('유효한 날짜를 입력하세요.');
 const offsets=new Set(Array.from({length:freq},(_,i)=>Math.floor(i*7/freq)));let rows=[],k=0;
 for(let i=0;i<days;i++){if(!offsets.has(i%7))continue;const day=new Date(+date+i*86400000).toISOString().slice(0,10);for(const channel of new Set(selected))rows.push({brand_id,goal,topic:topics[k%topics.length],channel,scheduled_date:day,scheduled_time:time});k++;}return rows;
}
export function recommend(brand){return {goal:'브랜드 인지도 및 정보 이해 향상',kpi:'조회수, 시청 지속 시간, 홈페이지 방문',topics:brand.name==='AI PICKSTER'?['경기 통계 읽는 방법','팀별 경기 기록 이해하기','데이터 시각화 소개','스포츠 분석의 불확실성','서비스 화면 사용법','통계 용어 설명','주간 데이터 학습 정리']:['브랜드 소개','상품 사용 방법','자주 묻는 질문','서비스 이용 안내','고객이 확인할 정보','공식 자료 소개','주간 정보 정리'],auto_prepare:false};}
