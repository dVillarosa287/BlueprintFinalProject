-- =====================================================================
-- File: 002_row_level_security.sql
--
-- Row Level Security (RLS) controls who can read/write rows directly
-- through Supabase's public API.
--
-- Our setup: logins are handled by OUR backend (users.json), not by
-- Supabase, so Supabase has no idea who the user is. That means:
--   - we turn RLS ON and add NO policies -> the public "anon" key and the
--     "authenticated" role can't read or write ANYTHING
--   - only our FastAPI backend can touch the tables, because it uses the
--     secret (service_role) key, which skips RLS
--   - the backend makes sure each user only sees their own reports by
--     adding  .eq("user_id", ...)  to every query (see report_service.py)
--
-- Run this AFTER 001_create_tables.sql
-- =====================================================================


-- Step 1: turn RLS on. With no policies, nothing gets through except the secret key.
alter table public.reports  enable row level security;
alter table public.analyses enable row level security;


-- Step 2: remove the old policies from when we used Google login (if they exist).
-- They used auth.uid(), which doesn't mean anything with our own accounts.
drop policy if exists "Users can view their own reports"    on public.reports;
drop policy if exists "Users can create their own reports"  on public.reports;
drop policy if exists "Users can update their own reports"  on public.reports;
drop policy if exists "Users can delete their own reports"  on public.reports;
drop policy if exists "Users can view their own analyses"   on public.analyses;
drop policy if exists "Users can create their own analyses" on public.analyses;
drop policy if exists "Users can delete their own analyses" on public.analyses;


-- Step 3 (extra safety): take away table permissions from the public roles too,
-- so even if someone adds a policy by accident later, the anon key still can't get in.
revoke all on public.reports  from anon, authenticated;
revoke all on public.analyses from anon, authenticated;


-- Step 4: give the BACKEND's role (service_role = the secret key) permission
-- to use the tables. Some Supabase projects don't grant this automatically,
-- and then every request fails with "permission denied for table reports".
grant usage on schema public to service_role;
grant select, insert, update, delete on public.reports  to service_role;
grant select, insert, update, delete on public.analyses to service_role;
