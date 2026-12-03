-- Additive migration for V2.2. Execute as postgres. No external API or publication.
begin;
create table if not exists public.auto_draft_runs (
 schedule_id uuid primary key references public.content_schedule(id) on delete cascade,
 owner_id uuid not null references auth.users(id) on delete cascade,
 brand_id uuid not null,
 plan_id uuid references public.plans(id) on delete set null,
 state text not null check(state in ('created','existing','failed')),
 attempts integer not null check(attempts between 1 and 3),
 attempted_at timestamptz not null default now(),
 error_code text,
 foreign key(brand_id,owner_id) references public.brands(id,owner_id) on delete cascade
);
alter table public.auto_draft_runs enable row level security;
revoke all on public.auto_draft_runs from public,anon,authenticated;
grant select on public.auto_draft_runs to authenticated;
drop policy if exists read_v23 on public.auto_draft_runs;
create policy read_v23 on public.auto_draft_runs for select to authenticated using(owner_id=auth.uid() or public.is_admin());
-- UTF-8 RFC3986 encoding, with no extension required.
create or replace function public.aw_encode_v23(v text) returns text language sql immutable strict set search_path='' as $$
 select coalesce(string_agg(case when b between 48 and 57 or b between 65 and 90 or b between 97 and 122 or b in (45,46,95,126) then chr(b) else '%'||upper(lpad(to_hex(b),2,'0')) end,'' order by i),'')
 from (select i,get_byte(convert_to(v,'UTF8'),i) b from generate_series(0,octet_length(convert_to(v,'UTF8'))-1) i) q
$$;
create or replace function public.aw_draft_v23(bname text, website text, description text, audience text, channel text, topic text, goal text, sid uuid) returns text language plpgsql immutable set search_path='' as $$
declare src text; tag text; hook text; p1 text; p2 text; p3 text; body text; structure text; link text:=''; base text; frag text; sep text;
begin
 case channel when 'YouTube Shorts' then src:='youtube'; tag:='Shorts'; when 'Instagram Reels' then src:='instagram'; tag:='Reels'; when 'TikTok' then src:='tiktok'; tag:='TikTok'; when '네이버 블로그' then src:='naver_blog'; tag:='정보정리'; else raise exception 'Unsupported channel'; end case;
 hook:=topic||', 어떤 점을 확인해야 할까요?';
 if bname='AI PICKSTER' then p1:='먼저 기록의 기간과 출처를 확인하세요.'; p2:='서로 같은 기준의 통계를 비교하세요.'; p3:='통계는 결과를 보장하지 않습니다.'; else p1:='공식 설명에서 기본 정보를 확인하세요.'; p2:='실제 사례와 조건을 비교해 보세요.'; p3:='궁금한 점은 공식 안내에서 확인하세요.'; end if;
 if src='naver_blog' then structure:=concat_ws(E'\n','1. '||hook,'2. '||p1,'3. '||p2,'4. '||p3); else structure:=concat_ws(E'\n','0~5초 | 내레이션: '||hook||E'\n화면: 제목 카드\n자막: '||hook,'5~15초 | 내레이션: '||p1||E'\n화면: 확인된 공식 자료\n자막: '||p1,'15~25초 | 내레이션: '||p2||E'\n화면: 검증된 비교 화면\n자막: '||p2,'25~30초 | 내레이션: '||p3||E'\n화면: 요약 카드\n자막: '||p3); end if;
 body:=case src when 'instagram' then concat_ws(E'\n',hook,'✓ '||p1,'✓ '||p2,p3) when 'tiktok' then topic||' 핵심 정리. '||p3 else concat_ws(E'\n',hook,left(description,1000),p1,p2,p3) end;
 -- Preserve fragments and non-UTM query values; skip pre-tagged/unsafe URLs rather than duplicate parameters.
 if website ~* '^https?://[^/@?#[:space:]]+([/?#][^[:space:]]*)?$' and website !~* '[?&]utm_' and length(website)<=2000 then
 base:=split_part(website,'#',1); frag:=case when strpos(website,'#')>0 then substr(website,strpos(website,'#')) else '' end;
 sep:=case when right(base,1) in ('?','&') then '' when strpos(base,'?')>0 then '&' else '?' end;
 link:=base||sep||'utm_source='||src||'&utm_medium=organic_social&utm_campaign=brand_awareness&utm_content='||public.aw_encode_v23(topic)||'&utm_id='||sid::text||frag;
 end if;
 return concat_ws(E'\n\n','[제목]'||E'\n'||topic||' | '||bname,'[대체 제목]'||E'\n'||topic||': 핵심 체크 포인트','[목표]'||E'\n'||left(goal,500)||' / '||left(audience,500),'[콘텐츠 구성]'||E'\n'||structure,'[게시 문구 초안 / 설명]'||E'\n'||body,'[해시태그]'||E'\n#'||regexp_replace(bname,'[^[:alnum:]]','','g')||' #'||regexp_replace(topic,'[^[:alnum:]]','','g')||' #'||tag,'[SEO 키워드]'||E'\n'||topic,'[추적 링크]'||E'\n'||case when link='' then '공개 URL 및 기존 UTM 확인 후 수동 설정' else link end,'[검수]'||E'\n규칙 기반 30초 초안. 실제 음성 길이, 사실, 출처, 소재 사용권 및 플랫폼 정책을 확인하세요. 자동 발행하지 않습니다.');
end $$;
create or replace function public.generate_due_v23() returns integer language plpgsql security invoker set search_path='' as $$
declare r record; pid uuid; n integer:=0; outcome text; err text;
begin
 -- Serialize this job to avoid overlapping executions.
 if not pg_try_advisory_xact_lock(2315023) then return 0; end if;
 for r in select s.*,b.name,b.website,b.description,b.audience,coalesce(a.attempts,0) as tries
 from public.content_schedule s join public.marketing_strategies m on (m.brand_id,m.owner_id)=(s.brand_id,s.owner_id)
 join public.brands b on (b.id,b.owner_id)=(s.brand_id,s.owner_id)
 left join public.auto_draft_runs a on a.schedule_id=s.id
 where m.auto_prepare and s.status in ('기획 예정','검토 필요') and (s.scheduled_date+s.scheduled_time)<=(now() at time zone 'Asia/Seoul')
 and (a.schedule_id is null or (a.state='failed' and a.attempts<3 and a.attempted_at<=now()-interval '15 minutes'))
 order by s.scheduled_date,s.scheduled_time,s.id limit 20 for update of s skip locked
 loop
 begin
 pid:=null; outcome:='created';
 select p.id into pid from public.plans p where (p.owner_id,p.brand_id,p.channel,p.topic,p.scheduled_date)=(r.owner_id,r.brand_id,r.channel,r.topic,r.scheduled_date) order by p.created_at,p.id limit 1;
 if pid is not null then outcome:='existing'; else
 insert into public.plans(owner_id,brand_id,channel,topic,goal,content,status,scheduled_date)
 values(r.owner_id,r.brand_id,r.channel,r.topic,r.goal,public.aw_draft_v23(r.name,r.website,r.description,r.audience,r.channel,r.topic,r.goal,r.id),'검토 대기',r.scheduled_date) returning id into pid;
 end if;
 insert into public.auto_draft_runs(schedule_id,owner_id,brand_id,plan_id,state,attempts,attempted_at,error_code) values(r.id,r.owner_id,r.brand_id,pid,outcome,r.tries+1,now(),null)
 on conflict(schedule_id) do update set plan_id=excluded.plan_id,state=excluded.state,attempts=excluded.attempts,attempted_at=excluded.attempted_at,error_code=null;
 update public.content_schedule set status='검토 필요',prepared_at=now() where id=r.id;
 n:=n+1;
 exception when others then
 get stacked diagnostics err=returned_sqlstate;
 insert into public.auto_draft_runs(schedule_id,owner_id,brand_id,state,attempts,attempted_at,error_code) values(r.id,r.owner_id,r.brand_id,'failed',r.tries+1,now(),err)
 on conflict(schedule_id) do update set state='failed',attempts=excluded.attempts,attempted_at=excluded.attempted_at,error_code=excluded.error_code;
 end;
 end loop;
 return n;
end $$;
revoke all on function public.aw_encode_v23(text),public.aw_draft_v23(text,text,text,text,text,text,text,uuid),public.generate_due_v23() from public,anon,authenticated;
commit;
