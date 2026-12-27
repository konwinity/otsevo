-- Otsevo accounts: run once in Supabase → SQL Editor.
-- Stores only: user id (from Supabase Auth), synced site settings, plan. E-mail stays in auth.users.

create table if not exists public.profiles (
  id         uuid primary key references auth.users (id) on delete cascade,
  settings   jsonb not null default '{}'::jsonb,
  plan       text  not null default 'free' check (plan in ('free', 'pro')),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

-- settings: a small JSON object only (also applied to an existing table)
alter table public.profiles drop constraint if exists profiles_settings_check;
alter table public.profiles add constraint profiles_settings_check
  check (jsonb_typeof(settings) = 'object' and octet_length(settings::text) < 8192);

alter table public.profiles enable row level security;

-- a user sees and edits only their own row
drop policy if exists "own profile read" on public.profiles;
create policy "own profile read" on public.profiles for select to authenticated using ((select auth.uid()) = id);
drop policy if exists "own profile update" on public.profiles;
create policy "own profile update" on public.profiles for update to authenticated
  using ((select auth.uid()) = id) with check ((select auth.uid()) = id);

-- users may change only `settings`; `plan` is changed by the admin / a future payment webhook (service role)
revoke all on public.profiles from anon, authenticated;
grant select (id, settings, plan) on public.profiles to authenticated;  -- id: needed for the ?id=eq. filter
grant select, insert, update, delete on public.profiles to service_role;     -- admin / future payment webhook
grant update (settings) on public.profiles to authenticated;

create or replace function public.touch_profile() returns trigger language plpgsql set search_path = '' as $$
begin new.updated_at := now(); return new; end $$;
drop trigger if exists profiles_touch on public.profiles;
create trigger profiles_touch before update on public.profiles for each row execute function public.touch_profile();

-- a profile row is created automatically on sign-up
create or replace function public.handle_new_user() returns trigger language plpgsql security definer set search_path = '' as $$
begin insert into public.profiles (id) values (new.id) on conflict do nothing; return new; end $$;
drop trigger if exists on_auth_user_created on auth.users;
create trigger on_auth_user_created after insert on auth.users for each row execute function public.handle_new_user();
-- users created before this script ran get their row too
insert into public.profiles (id) select id from auth.users on conflict do nothing;

-- trigger functions are not API endpoints (Supabase exposes public functions via /rest/v1/rpc)
revoke all on function public.handle_new_user() from public, anon, authenticated;
revoke all on function public.touch_profile() from public, anon, authenticated;

-- RODO art. 17: the user deletes their own account (profile goes with it via ON DELETE CASCADE)
create or replace function public.delete_me() returns void language plpgsql security definer set search_path = '' as $$
begin
  if auth.uid() is null then raise exception 'not signed in'; end if;
  delete from auth.users where id = auth.uid();
end $$;
revoke all on function public.delete_me() from public, anon;
revoke all on function public.delete_me() from authenticated;
grant execute on function public.delete_me() to authenticated;

-- ------------------------------------------------------------------ feedback («Ошибка» / «Шум» on a card)
-- Insert-only for signed-in users; nobody can read others' rows through the API. Fixed kinds, no free text
-- (no personal data beyond the account id). Rows go away with the account (on delete cascade).
create table if not exists public.feedback (
  id         bigint generated always as identity primary key,
  user_id    uuid not null default auth.uid() references auth.users(id) on delete cascade,
  item_id    text not null check (item_id ~ '^[0-9a-f]{16}$'),
  kind       text not null check (kind in ('error', 'noise')),
  created_at timestamptz not null default now(),
  unique (user_id, item_id, kind)
);
alter table public.feedback enable row level security;
revoke all on public.feedback from public, anon, authenticated;
grant insert (item_id, kind) on public.feedback to authenticated;
drop policy if exists feedback_insert_own on public.feedback;
create policy feedback_insert_own on public.feedback for insert to authenticated with check (user_id = auth.uid());

-- at most 50 marks per user per day: the free database must not be flooded
create or replace function public.feedback_limit() returns trigger language plpgsql security definer set search_path = '' as $$
begin
  -- serialize one user's parallel inserts, otherwise each sees the old count
  perform pg_advisory_xact_lock(hashtextextended(new.user_id::text, 0));
  if (select count(*) from public.feedback f where f.user_id = new.user_id and f.created_at > now() - interval '1 day') >= 50 then
    raise exception 'feedback limit reached';
  end if;
  return new;
end $$;
revoke all on function public.feedback_limit() from public, anon, authenticated;
drop trigger if exists feedback_limit on public.feedback;
create trigger feedback_limit before insert on public.feedback for each row execute function public.feedback_limit();
