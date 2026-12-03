-- Run as postgres in SQL Editor. Requires two existing confirmed NON-admin test accounts.
-- Inserts only temporary test data, all rolled back. No passwords or keys required.
begin;
do $$ declare a uuid; b uuid; ba uuid; bb uuid; bc uuid; begin
 select id into a from auth.users u where email_confirmed_at is not null and not exists(select 1 from public.admins x where x.user_id=u.id) order by id limit 1;
 select id into b from auth.users u where email_confirmed_at is not null and id<>a and not exists(select 1 from public.admins x where x.user_id=u.id) order by id limit 1;
 if a is null or b is null then raise exception 'Two confirmed non-admin test accounts required'; end if;
 insert into public.brands(owner_id,name) values(a,'RLS TEST A '||gen_random_uuid()) returning id into ba;
 insert into public.brands(owner_id,name) values(b,'RLS TEST B '||gen_random_uuid()) returning id into bb;
 insert into public.plans(owner_id,brand_id,channel,topic,content) values(a,ba,'YouTube Shorts','test','test'),(b,bb,'YouTube Shorts','test','test');
 insert into public.marketing_strategies(owner_id,brand_id,goal,topics) values(a,ba,'test',array['test']),(b,bb,'test',array['test']);
 insert into public.content_schedule(owner_id,brand_id,channel,topic,scheduled_date,scheduled_time) values(a,ba,'YouTube Shorts','test',current_date,'18:00'),(b,bb,'YouTube Shorts','test',current_date,'18:00');
 perform set_config('request.jwt.claim.sub',a::text,true); perform set_config('request.jwt.claims',json_build_object('sub',a,'role','authenticated')::text,true);
 insert into public.brands(owner_id,name) values(b,'RLS TEST C '||gen_random_uuid()) returning id into bc;
 perform set_config('awtest.bc',bc::text,true);
 perform set_config('awtest.ba',ba::text,true); perform set_config('awtest.bb',bb::text,true);
end $$;
set local role authenticated;
do $$ declare ba uuid:=current_setting('awtest.ba')::uuid; bb uuid:=current_setting('awtest.bb')::uuid; t text; n integer; col text; begin
 if public.is_admin() then raise exception 'Test user must not be admin'; end if;
 foreach t in array array['brands','plans','marketing_strategies','content_schedule'] loop
 col:=case when t='brands' then 'id' else 'brand_id' end;
 execute format('select count(*) from public.%I where %I=$1',t,col) into n using ba; if n<>1 then raise exception 'Own row not visible: %',t; end if;
 execute format('select count(*) from public.%I where %I=$1',t,col) into n using bb; if n<>0 then raise exception 'Other row visible: %',t; end if;
 execute format('update public.%I set owner_id=owner_id where %I=$1',t,col) using bb; get diagnostics n=row_count; if n<>0 then raise exception 'Other row updated: %',t; end if;
 execute format('delete from public.%I where %I=$1',t,col) using bb; get diagnostics n=row_count; if n<>0 then raise exception 'Other row deleted: %',t; end if;
 end loop;
 begin insert into public.marketing_strategies(brand_id,goal,topics) values(current_setting('awtest.bc')::uuid,'test',array['test']); raise exception 'Cross-brand insert unexpectedly succeeded'; exception when foreign_key_violation or insufficient_privilege then null; end;
 begin insert into public.content_schedule(brand_id,channel,topic,scheduled_date,scheduled_time) values(bb,'TikTok','test',current_date,'18:00'); raise exception 'Cross-brand schedule insert unexpectedly succeeded'; exception when foreign_key_violation or insufficient_privilege then null; end;
 if has_function_privilege(current_user,'public.prepare_due_v22()','EXECUTE') then raise exception 'Cron function exposed'; end if;
end $$;
reset role;
rollback;
select 'PASS: own read, cross-customer read/update/delete blocked, cross-brand insert blocked, cron function private' as result;
