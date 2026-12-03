-- Replace email below with the confirmed owner account, then run after signup.
-- This script grants read-only cross-customer visibility; normal writes remain owner-only.
do $$
declare uid uuid;
begin
 select id into uid from auth.users where email = 'REPLACE_WITH_YOUR_EMAIL' and email_confirmed_at is not null;
 if uid is null then raise exception 'Confirmed user not found'; end if;
 insert into public.admins(user_id) values(uid) on conflict do nothing;
 insert into public.brands(owner_id,name,website,description,audience) values(uid,'AI PICKSTER','https://ahne119.github.io/ai-pickster/','스포츠 경기 기록 및 통계 데이터 분석 서비스. 예측 결과는 참고 정보이며 결과를 보장하지 않습니다.','스포츠 데이터와 경기 통계에 관심 있는 성인') on conflict(owner_id,name) do nothing;
end $$;
