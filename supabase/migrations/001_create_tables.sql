-- =====================================================================
-- STAGE 1: Database setup
-- File: 001_create_tables.sql
--
-- This file creates the two main tables for our app:
--   1. reports  -> the "settings" a user picks (ticker, dates, benchmark, etc.)
--   2. analyses -> the actual results we calculate for a report
--
-- Users and passwords are NOT stored here - they're in backend/data/users.json.
-- Each report just remembers the id of the user who owns it.
--
-- One report can have MANY analyses (every time the user edits the ticker,
-- dates, or benchmark we run a new analysis and save it as a new row).
--
-- Run this in the Supabase SQL Editor BEFORE 002_row_level_security.sql
-- =====================================================================


-- ---------------------------------------------------------------------
-- REPORTS TABLE
-- Each row belongs to one user (user_id = their id from users.json)
-- ---------------------------------------------------------------------
create table if not exists public.reports (
    id               uuid primary key default gen_random_uuid(),

    -- the user's id from backend/data/users.json (our own accounts, not Supabase Auth)
    user_id          uuid not null,

    title            text not null,
    ticker           text not null,                 -- e.g. 'AAPL'
    benchmark        text not null default 'SPY',   -- what we compare against for beta
    start_date       date,                          -- null = use ALL available history
    end_date         date,                          -- null = up to today
    risk_free_rate   numeric(6, 4) not null default 0.04,  -- 0.04 = 4% per year (for Sharpe)
    notes            text,

    created_at       timestamptz not null default now(),
    updated_at       timestamptz not null default now(),
    last_refreshed_at timestamptz,

    -- simple sanity checks so bad data can't get into the table
    constraint ticker_not_blank check (length(trim(ticker)) > 0),
    constraint valid_date_range check (start_date is null or end_date is null or start_date < end_date),
    constraint valid_risk_free check (risk_free_rate >= 0 and risk_free_rate < 1)
);


-- ---------------------------------------------------------------------
-- ANALYSES TABLE
-- Stores the numbers our Python pipeline calculates.
-- Each metric gets its own column so we can query/sort them with SQL.
-- ---------------------------------------------------------------------
create table if not exists public.analyses (
    id                 uuid primary key default gen_random_uuid(),

    -- if a report gets deleted, all of its analyses get deleted too (cascade)
    report_id          uuid not null references public.reports (id) on delete cascade,
    user_id            uuid not null,

    -- info about the data we used
    ticker             text not null,
    benchmark          text not null,
    data_start         date,
    data_end           date,
    trading_days       integer,

    -- performance metrics
    start_price        numeric,
    end_price          numeric,
    all_time_return    numeric,   -- 1.5 means +150%
    cagr               numeric,   -- compound annual growth rate

    -- risk metrics
    volatility         numeric,   -- annualized standard deviation of daily returns
    max_drawdown       numeric,   -- worst peak-to-bottom drop (negative number)
    var_95             numeric,   -- 1-day 95% Value at Risk (positive number = loss)
    sharpe_ratio       numeric,
    beta               numeric,   -- vs the benchmark

    created_at         timestamptz not null default now()
);


-- ---------------------------------------------------------------------
-- INDEXES
-- These make the most common lookups faster
-- ---------------------------------------------------------------------
create index if not exists reports_user_id_idx   on public.reports (user_id);
create index if not exists analyses_report_id_idx on public.analyses (report_id, created_at desc);
create index if not exists analyses_user_id_idx   on public.analyses (user_id);


-- ---------------------------------------------------------------------
-- TRIGGER: keep updated_at correct
-- Every time a report row is UPDATEd, this sets updated_at = now()
-- so we don't have to remember to do it in Python.
-- ---------------------------------------------------------------------
create or replace function public.set_updated_at()
returns trigger
language plpgsql
as $$
begin
    new.updated_at = now();
    return new;
end;
$$;

drop trigger if exists reports_set_updated_at on public.reports;
create trigger reports_set_updated_at
    before update on public.reports
    for each row
    execute function public.set_updated_at();


-- ---------------------------------------------------------------------
-- UPGRADE: if you ran an older version of this file (from when we used
-- Google login), user_id was linked to Supabase's auth.users table.
-- These lines remove that link. They do nothing on a fresh database.
-- ---------------------------------------------------------------------
alter table public.reports  drop constraint if exists reports_user_id_fkey;
alter table public.reports  alter column user_id drop default;
alter table public.analyses drop constraint if exists analyses_user_id_fkey;
alter table public.analyses alter column user_id drop default;
