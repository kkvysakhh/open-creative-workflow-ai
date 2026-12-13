-- Disposable CI PostgreSQL only. Expect schema_v10_fresh.sql and migration_v07.sql.
-- Synthetic identities and fixtures are in one transaction; always rolled back.
begin;
insert into auth.users(id) values
 ('11111111-1111-4111-8111-111111111111'), ('22222222-2222-4222-8222-222222222222');

set local role authenticated;
do $$ begin
  if not row_security_active('public.tasks') or not row_security_active('public.artwork_events') then
    raise exception 'RLS is not active for the synthetic authenticated role';
  end if;
end $$;
select set_config('request.jwt.claim.sub','11111111-1111-4111-8111-111111111111',true);
insert into public.tasks(user_id,work,category,assigned_to,deadline,priority,status)
values(auth.uid(),'CI fictional task A','Artwork','','2030-01-01','Medium','Pending');
do $$
declare a_id uuid;
begin
  select id into strict a_id from public.tasks where work='CI fictional task A';
  if (select count(*) from public.tasks) <> 1 then raise exception 'A visibility failed'; end if;
  update public.tasks set assigned_to='Fictional A', status='Assigned' where id=a_id;
  if not exists(select 1 from public.tasks where id=a_id and status='Assigned') then raise exception 'A update failed'; end if;
  begin
    insert into public.tasks(user_id,work,category,deadline)
    values('22222222-2222-4222-8222-222222222222','forged','Artwork','2030-01-01');
    raise exception 'Forged insert permitted' using errcode='XX000';
  exception when insufficient_privilege then null;
  end;
  begin
    update public.tasks set user_id='22222222-2222-4222-8222-222222222222' where id=a_id;
    raise exception 'Owner change permitted' using errcode='XX000';
  exception when insufficient_privilege then null;
  end;
  insert into public.artwork_events(task_id,user_id,sequence,revision,action,stage,confirmed)
    values(a_id,auth.uid(),1,1,'create_revision','Draft',true);
  insert into public.artwork_events(task_id,user_id,sequence,revision,action,stage,confirmed,reference)
    values(a_id,auth.uid(),2,1,'submit_proof','Under review',true,'fictional.pdf');
  begin
    insert into public.artwork_events(task_id,user_id,sequence,revision,action,stage,confirmed)
      values(a_id,auth.uid(),3,1,'record_delivery','Delivered',true);
    raise exception 'Invalid transition permitted' using errcode='XX000';
  exception when raise_exception then null;
  end;
  begin
    update public.artwork_events set note='unexpected change' where task_id=a_id;
    raise exception 'Append-only update permitted' using errcode='XX000';
  exception when insufficient_privilege then null;
  end;
  if (select count(*) from public.artwork_events) <> 2 then raise exception 'A history failed'; end if;
  -- Share only a synthetic task ID with the test, to attack it from B.
  perform set_config('test.task_a_id',a_id::text,true);
end $$;

select set_config('request.jwt.claim.sub','22222222-2222-4222-8222-222222222222',true);
do $$
declare a_id uuid := current_setting('test.task_a_id')::uuid;
  b_id uuid;
  affected integer;
begin
  if exists(select 1 from public.tasks where id=a_id) then raise exception 'Cross-owner task read'; end if;
  if exists(select 1 from public.artwork_events where task_id=a_id) then raise exception 'Cross-owner artwork read'; end if;
  update public.tasks set status='Completed' where id=a_id;
  get diagnostics affected = row_count;
  if affected <> 0 then raise exception 'Cross-owner update'; end if;
  delete from public.tasks where id=a_id;
  get diagnostics affected = row_count;
  if affected <> 0 then raise exception 'Cross-owner delete'; end if;
  begin
    insert into public.artwork_events(task_id,user_id,sequence,revision,action,stage,confirmed)
      values(a_id,auth.uid(),3,1,'approve_proof','Approved',true);
    raise exception 'Foreign artwork write permitted' using errcode='XX000';
  exception when raise_exception or insufficient_privilege then null;
  end;
  insert into public.tasks(user_id,work,category,deadline) values(auth.uid(),'CI fictional task B','Artwork','2030-01-02') returning id into b_id;
  insert into public.artwork_events(task_id,user_id,sequence,revision,action,stage,confirmed)
    values(b_id,auth.uid(),1,1,'create_revision','Draft',true);
  if (select count(*) from public.tasks) <> 1 then raise exception 'B visibility failed'; end if;
  if (select count(*) from public.artwork_events) <> 1 then raise exception 'B history failed'; end if;
  perform set_config('test.task_b_id',b_id::text,true);
end $$;

select set_config('request.jwt.claim.sub','11111111-1111-4111-8111-111111111111',true);
do $$ begin
  if (select count(*) from public.tasks) <> 1 or
     exists(select 1 from public.tasks where id=current_setting('test.task_b_id')::uuid)
  then raise exception 'Reverse isolation failed'; end if;
  delete from public.tasks where id=current_setting('test.task_a_id')::uuid;
  if exists(select 1 from public.artwork_events) then raise exception 'Artwork cascade failed'; end if;
end $$;
reset role;
set local role anon;
select set_config('request.jwt.claim.sub','',true);
do $$ begin
  begin
    perform count(*) from public.tasks;
    raise exception 'Anonymous task access permitted' using errcode='XX000';
  exception when insufficient_privilege then null; end;
  begin
    perform count(*) from public.artwork_events;
    raise exception 'Anonymous artwork access permitted' using errcode='XX000';
  exception when insufficient_privilege then null; end;
end $$;
reset role;
rollback;
