// Ported from V1.7 advanced.py, posts.py and core.py; deterministic draft, no external AI call.
export const channels=['YouTube Shorts','Instagram Reels','TikTok','네이버 블로그'];
export const seed={name:'AI PICKSTER',website:'https://ahne119.github.io/ai-pickster/',description:'스포츠 경기 기록 및 통계 데이터 분석 서비스. 예측 결과는 참고 정보이며 결과를 보장하지 않습니다.',audience:'스포츠 데이터와 경기 통계에 관심 있는 성인'};
export function tracking(url,channel,campaign,topic){if(!url.trim())return '';let u=new URL(url);if(!['http:','https:'].includes(u.protocol)||u.username||u.password)throw Error('공개 HTTP/HTTPS 주소를 입력하세요.');for(const k of [...u.searchParams.keys()])if(['utm_source','utm_medium','utm_campaign','utm_content'].includes(k.toLowerCase()))u.searchParams.delete(k);Object.entries({utm_source:['youtube','instagram','tiktok','naver_blog'][channels.indexOf(channel)],utm_medium:'organic_social',utm_campaign:campaign.trim()||'brand_awareness',utm_content:topic}).forEach(([k,v])=>u.searchParams.set(k,v));return u.toString()}
export function draft(b,ch,topic,goal,d=30,tone='정보 전달형',campaign='brand_awareness'){
 topic=topic.trim(); if(!topic||!channels.includes(ch)||![15,30,45,60].includes(d))throw Error('주제, 채널, 영상 길이를 확인하세요.');
 const sports=b.name==='AI PICKSTER', points=sports?['먼저 기록의 기간과 출처를 확인하세요.','서로 같은 기준의 통계를 비교하세요.','통계는 결과를 보장하지 않습니다.']:['먼저 공식 설명에서 기본 정보를 확인하세요.','실제 사용 사례와 조건을 비교해 보세요.','궁금한 점은 공식 안내에서 확인하세요.'];
 const hook= tone==='친근한 설명형'?`${topic}, 어렵게 느껴지셨나요?`:tone==='전문가형'?`${topic}의 핵심 확인 기준을 살펴봅니다.`:`${topic}, 어떤 점을 확인해야 할까요?`;
 const tags=[...new Set([b.name.replace(/[^\p{L}\p{N}]/gu,''),...(sports?['스포츠통계','데이터분석']:['브랜드소개','정보콘텐츠']),...topic.match(/[\p{L}\p{N}]+/gu)?.slice(0,3)||[],['Shorts','Reels','TikTok','정보정리'][channels.indexOf(ch)]])].filter(Boolean).map(x=>'#'+x).join(' ');
 const bounds=[0,Math.max(3,Math.floor(d/6)),Math.floor(d/2),Math.floor(d*5/6),d], lines=[hook,...points], visuals=['제목 카드','확인된 공식 자료','검증된 비교 화면','요약 카드'];
 const structure=ch===channels[3]?lines.map((x,i)=>`${i+1}. ${x}`).join('\n'):lines.map((x,i)=>`${bounds[i]}~${bounds[i+1]}초 | 내레이션: ${x}\n화면: ${visuals[i]}\n자막: ${x}`).join('\n');
 const body=ch===channels[2]?`${topic} 핵심 정리. ${points[2]}`:ch===channels[1]?`${hook}\n\n✓ ${points[0]}\n✓ ${points[1]}\n\n${points[2]}`:`${hook}\n${b.description}\n${points.join('\n')}`;
 return `[제목]\n${topic} | ${b.name}\n\n[대체 제목]\n${topic}: 핵심 체크 포인트\n${topic}, 처음이라면 이렇게 확인하세요\n\n[목표]\n${goal||'브랜드 인지도 향상'} / ${b.audience}\n\n[콘텐츠 구성]\n${structure}\n\n[게시 문구 초안]\n${body}\n\n[해시태그]\n${tags}\n\n[SEO 키워드]\n${topic}\n\n[추적 링크]\n${tracking(b.website,ch,campaign,topic)}\n\n[검수]\n출처, 저작권, 플랫폼 정책, 과장 표현 및 고객 승인 확인. 실제 음성 길이 조정 필요.\n※ 규칙 기반 초안이며 자동 발행하지 않습니다.`;
}
