-- REVIEW ONLY: apply only with project owner's explicit approval.
-- Additive migration; no changes to existing task policies or data.
begin;
-- Match the existing tasks primary key type (UUID or integer).
do $$
declare id_type text;
begin
  select pg_catalog.format_type(a.atttypid,a.atttypmod) into id_type
  from pg_catalog.pg_attribute a
  where a.attrelid='public.tasks'::regclass and a.attname='id' and not a.attisdropped;
  if id_type not in ('uuid','bigint','integer','smallint') or id_type is null then
    raise exception 'Unsupported tasks.id type; review migration';
  end if;
  execute format('create table public.artwork_events (
    task_id %s not null references public.tasks(id) on delete cascade,
    user_id uuid not null references auth.users(id) on delete cascade,
    sequence integer not null check (sequence > 0),
    revision integer not null check (revision > 0),
    action text not null,
    stage text not null,
    note text not null default '''' check (length(note) <= 2000),
    reference text not null default '''' check (length(reference) <= 500),
    confirmed boolean not null check (confirmed),
    created_at timestamptz not null default clock_timestamp(),
    primary key (task_id, sequence)
  )',id_type);
end $$;
alter table public.artwork_events enable row level security;
revoke all on public.artwork_events from public, anon, authenticated;
grant select, insert on public.artwork_events to authenticated;
create index artwork_events_owner on public.artwork_events(user_id,task_id);
create policy artwork_read_own on public.artwork_events for select to authenticated
using (user_id = (select auth.uid()) and exists (
  select 1 from public.tasks t where t.id = artwork_events.task_id and t.user_id = (select auth.uid())
));
create policy artwork_insert_own on public.artwork_events for insert to authenticated
with check (user_id = (select auth.uid()) and exists (
  select 1 from public.tasks t where t.id = artwork_events.task_id and t.user_id = (select auth.uid())
));
-- Invoker trigger: respects RLS, stamps server time, validates transitions.
-- Primary key rejects concurrent submissions for the same sequence.
create function public.validate_artwork_event() returns trigger
language plpgsql security invoker set search_path = '' as $$
declare
  prior public.artwork_events%rowtype;
  old_stage text; old_revision integer; next_stage text;
begin
  if auth.uid() is null or new.user_id <> auth.uid() then
    raise exception 'Artwork access denied';
  end if;
  if not exists (select 1 from public.tasks t where t.id=new.task_id and t.user_id=auth.uid()) then
    raise exception 'Artwork access denied';
  end if;
  select * into prior from public.artwork_events e where e.task_id=new.task_id
    order by e.sequence desc limit 1;
  old_stage := coalesce(prior.stage,'Not started');
  old_revision := coalesce(prior.revision,0);
  if new.sequence <> coalesce(prior.sequence,0)+1 then raise exception 'Stale artwork history'; end if;
  next_stage := case
    when old_stage in ('Not started','Changes requested') and new.action='create_revision' then 'Draft'
    when old_stage='Draft' and new.action='submit_proof' then 'Under review'
    when old_stage='Under review' and new.action='request_changes' then 'Changes requested'
    when old_stage='Under review' and new.action='approve_proof' then 'Approved'
    when old_stage='Approved' and new.action='record_delivery' then 'Delivered'
    else null end;
  if next_stage is null or new.stage <> next_stage
    or new.revision <> old_revision + (case when new.action='create_revision' then 1 else 0 end)
    or new.confirmed is distinct from true then raise exception 'Invalid artwork transition'; end if;
  if new.action='request_changes' and new.note !~ '[^[:space:]]' then raise exception 'Feedback required'; end if;
  if new.action in ('submit_proof','record_delivery') and new.reference !~ '[^[:space:]]' then raise exception 'Reference required'; end if;
  new.created_at := greatest(clock_timestamp(),prior.created_at);
  return new;
end $$;
revoke all on function public.validate_artwork_event() from public, anon, authenticated;
create trigger artwork_validate_insert before insert on public.artwork_events
for each row execute function public.validate_artwork_event();
commit;
