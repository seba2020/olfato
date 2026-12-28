create table public.editions (
 day date primary key,
 stories jsonb not null check (jsonb_array_length(stories) > 0)
);
alter table public.editions enable row level security;
revoke all on public.editions from anon, authenticated;
grant select on public.editions to anon, authenticated;
grant select, insert, update on public.editions to service_role;
create policy read_editions on public.editions for select using (true);
