-- Физиканы интеграциялап оқыту әдістемесі — Supabase schema
-- Run once in Supabase Dashboard → SQL Editor → New query → Run.

-- 1. Profiles (one row per user, created automatically on sign-up)
create table if not exists public.profiles (
  id          uuid primary key references auth.users (id) on delete cascade,
  full_name   text check (char_length(full_name) <= 120),
  role        text not null default 'student' check (role in ('student', 'pupil', 'teacher')),
  created_at  timestamptz not null default now()
);
alter table public.profiles enable row level security;

drop policy if exists "profiles: read own" on public.profiles;
drop policy if exists "profiles: insert own" on public.profiles;
drop policy if exists "profiles: update own" on public.profiles;
create policy "profiles: read own"   on public.profiles for select using (auth.uid() = id);
create policy "profiles: insert own" on public.profiles for insert with check (auth.uid() = id);
create policy "profiles: update own" on public.profiles for update using (auth.uid() = id) with check (auth.uid() = id);

create or replace function public.handle_new_user()
returns trigger language plpgsql security definer set search_path = '' as $$
begin
  insert into public.profiles (id, full_name, role)
  values (
    new.id,
    left(new.raw_user_meta_data ->> 'full_name', 120),
    case when new.raw_user_meta_data ->> 'role' in ('student', 'pupil', 'teacher')
         then new.raw_user_meta_data ->> 'role' else 'student' end
  )
  on conflict (id) do nothing;
  return new;
end;
$$;

drop trigger if exists on_auth_user_created on auth.users;
create trigger on_auth_user_created
  after insert on auth.users
  for each row execute procedure public.handle_new_user();

-- 2. Test results (every attempt is stored)
create table if not exists public.test_results (
  id          bigint generated always as identity primary key,
  user_id     uuid not null default auth.uid() references auth.users (id) on delete cascade,
  subject     text not null check (subject in ('bio', 'math', 'chem', 'inf', 'hist', 'pe')),
  score       int  not null check (score >= 0),
  total       int  not null check (total > 0 and score <= total),
  percent     int  not null check (percent between 0 and 100),
  created_at  timestamptz not null default now()
);
create index if not exists test_results_user_idx on public.test_results (user_id, created_at desc);
alter table public.test_results enable row level security;

drop policy if exists "results: read own" on public.test_results;
drop policy if exists "results: insert own" on public.test_results;
create policy "results: read own"   on public.test_results for select using (auth.uid() = user_id);
create policy "results: insert own" on public.test_results for insert with check (auth.uid() = user_id);

-- 3. Lecture progress (which of the 15 lectures the user has read)
create table if not exists public.lecture_progress (
  user_id   uuid not null default auth.uid() references auth.users (id) on delete cascade,
  lecture   int  not null check (lecture between 1 and 15),
  read_at   timestamptz not null default now(),
  primary key (user_id, lecture)
);
alter table public.lecture_progress enable row level security;

drop policy if exists "progress: read own" on public.lecture_progress;
drop policy if exists "progress: insert own" on public.lecture_progress;
drop policy if exists "progress: delete own" on public.lecture_progress;
create policy "progress: read own"   on public.lecture_progress for select using (auth.uid() = user_id);
create policy "progress: insert own" on public.lecture_progress for insert with check (auth.uid() = user_id);
create policy "progress: delete own" on public.lecture_progress for delete using (auth.uid() = user_id);
