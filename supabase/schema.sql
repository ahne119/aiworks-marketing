-- Run once in Supabase SQL editor. No service-role key in the website.
begin;
create table public.admins(user_id uuid primary key references auth.users(id) on delete cascade);
alter table public.admins enable row level security;
revoke all on public.admins from anon, authenticated;
create function public.is_admin() returns boolean language sql stable security definer set search_path = '' as $$ select exists(select 1 from public.admins where user_id = auth.uid()) $$;
revoke all on function public.is_admin() from public;
grant execute on function public.is_admin() to authenticated;
create table public.brands (
 id uuid primary key default gen_random_uuid(), owner_id uuid not null default auth.uid() references auth.users(id) on delete cascade,
 name text not null check(length(name) between 1 and 100), website text not null default '', description text not null default '', audience text not null default '', created_at timestamptz not null default now(), unique(owner_id,name), unique(id,owner_id)
);
create table public.plans (
 id uuid primary key default gen_random_uuid(), owner_id uuid not null default auth.uid() references auth.users(id) on delete cascade,
 brand_id uuid not null, channel text not null check(channel in ('YouTube Shorts','Instagram Reels','TikTok','네이버 블로그')), topic text not null check(length(topic) between 1 and 200), goal text not null default '', content text not null check(length(content) between 1 and 20000), status text not null default '검토 대기' check(status in ('검토 대기','검토 완료')), scheduled_date date, created_at timestamptz not null default now(), foreign key(brand_id,owner_id) references public.brands(id,owner_id) on delete cascade
);
alter table public.brands enable row level security;
alter table public.plans enable row level security;
revoke all on public.brands,public.plans from anon,authenticated;
grant select,insert,update,delete on public.brands,public.plans to authenticated;
create policy brands_read on public.brands for select to authenticated using(owner_id=auth.uid() or public.is_admin());
create policy brands_write on public.brands for insert to authenticated with check(owner_id=auth.uid());
create policy brands_update on public.brands for update to authenticated using(owner_id=auth.uid()) with check(owner_id=auth.uid());
create policy brands_delete on public.brands for delete to authenticated using(owner_id=auth.uid());
create policy plans_read on public.plans for select to authenticated using(owner_id=auth.uid() or public.is_admin());
create policy plans_write on public.plans for insert to authenticated with check(owner_id=auth.uid());
create policy plans_update on public.plans for update to authenticated using(owner_id=auth.uid()) with check(owner_id=auth.uid());
create policy plans_delete on public.plans for delete to authenticated using(owner_id=auth.uid());
create index plans_owner on public.plans(owner_id,created_at desc);
commit;
