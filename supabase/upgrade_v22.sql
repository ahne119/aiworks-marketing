-- Existing V2.0 database only. Additive migration, safe to repeat.
begin;
create table if not exists public.marketing_strategies (
 brand_id uuid primary key, owner_id uuid not null default auth.uid(),
 goal text not null check(length(goal) between 1 and 500), kpi text not null default '',
 topics text[] not null check(cardinality(topics) between 1 and 30),
 auto_prepare boolean not null default false,
 foreign key(brand_id,owner_id) references public.brands(id,owner_id) on delete cascade
);
create table if not exists public.content_schedule (
 id uuid primary key default gen_random_uuid(), brand_id uuid not null, owner_id uuid not null default auth.uid(),
 channel text not null check(channel in ('YouTube Shorts','Instagram Reels','TikTok','네이버 블로그')),
 topic text not null check(length(topic) between 1 and 200), goal text not null default '',
 scheduled_date date not null, scheduled_time time not null, status text not null default '기획 예정' check(status in ('기획 예정','검토 필요','제작 중','검토 완료','발행 완료','보류')),
 prepared_at timestamptz,
 foreign key(brand_id,owner_id) references public.brands(id,owner_id) on delete cascade,
 unique(brand_id,channel,scheduled_date)
);
create index if not exists schedule_due_v22 on public.content_schedule(scheduled_date,scheduled_time) where status='기획 예정';
do $$ declare t text; begin foreach t in array array['marketing_strategies','content_schedule'] loop
 execute format('alter table public.%I enable row level security',t);
 execute format('revoke all on public.%I from public,anon,authenticated',t);
 execute format('grant select,insert,update,delete on public.%I to authenticated',t);
 execute format('drop policy if exists read_v22 on public.%I',t);
 execute format('drop policy if exists insert_v22 on public.%I',t);
 execute format('drop policy if exists update_v22 on public.%I',t);
 execute format('drop policy if exists delete_v22 on public.%I',t);
 execute format('create policy read_v22 on public.%I for select to authenticated using (owner_id=auth.uid() or public.is_admin())',t);
 execute format('create policy insert_v22 on public.%I for insert to authenticated with check (owner_id=auth.uid())',t);
 execute format('create policy update_v22 on public.%I for update to authenticated using (owner_id=auth.uid()) with check (owner_id=auth.uid())',t);
 execute format('create policy delete_v22 on public.%I for delete to authenticated using (owner_id=auth.uid())',t);
end loop; end $$;
-- Atomic and idempotent: schedule row itself is the automation queue. No external posting.
create or replace function public.prepare_due_v22() returns integer language plpgsql security invoker set search_path='' as $$
declare n integer; begin
 with due as (select s.id from public.content_schedule s join public.marketing_strategies m on m.brand_id=s.brand_id and m.owner_id=s.owner_id where m.auto_prepare and s.status='기획 예정' and (s.scheduled_date+s.scheduled_time) <= (now() at time zone 'Asia/Seoul') order by s.scheduled_date,s.scheduled_time,s.id limit 100 for update of s skip locked)
 update public.content_schedule s set status='검토 필요',prepared_at=now() from due where s.id=due.id;
 get diagnostics n=row_count; return n;
end $$;
revoke all on function public.prepare_due_v22() from public,anon,authenticated;
commit;
