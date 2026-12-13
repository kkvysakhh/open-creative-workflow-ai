-- FRESH INSTALL ONLY. Run in an unused Supabase project after review.
-- This script refuses to modify an existing tasks or artwork_events table.
-- After successful execution apply migration_v07.sql once.
begin;
do $$
begin
  if to_regclass('public.tasks') is not null or to_regclass('public.artwork_events') is not null then
    raise exception 'Existing workspace schema detected; stop and review, do not apply this fresh-install script.';
  end if;
end $$;

create table public.tasks (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users(id) on delete cascade,
  work text not null check (work ~ '[^[:space:]]'),
  category text not null check (category ~ '[^[:space:]]'),
  assigned_to text not null default '',
  deadline date not null,
  priority text not null default 'Medium' check (priority in ('Low','Medium','High')),
  status text not null default 'Pending' check (status in ('Pending','Assigned','In Progress','Proof Sent','Completed')),
  created_at timestamptz not null default clock_timestamp()
);
create index tasks_owner_created on public.tasks(user_id, created_at desc, id);
alter table public.tasks enable row level security;
revoke all on public.tasks from public, anon, authenticated;
grant select, delete on public.tasks to authenticated;
grant insert (user_id, work, category, assigned_to, deadline, priority, status) on public.tasks to authenticated;
grant update (work, category, assigned_to, deadline, priority, status) on public.tasks to authenticated;

create policy tasks_read_own on public.tasks for select to authenticated
using (user_id = (select auth.uid()));
create policy tasks_insert_own on public.tasks for insert to authenticated
with check (user_id = (select auth.uid()));
create policy tasks_update_own on public.tasks for update to authenticated
using (user_id = (select auth.uid()))
with check (user_id = (select auth.uid()));
create policy tasks_delete_own on public.tasks for delete to authenticated
using (user_id = (select auth.uid()));
commit;
