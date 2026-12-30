-- Readings a signed-in user agreed to save, and how they turned out. Run once in Supabase before deploying.
create table if not exists public.vedic_readings (
  id bigint generated always as identity primary key,
  orcid text not null references public.vedic_users (orcid) on delete cascade,
  created_at timestamptz not null default now(),
  kind text not null check (kind in ('past_claim', 'advice', 'window')),
  statement text not null,
  basis text not null default '',
  replaces_id bigint,
  reason_for_change text,
  outcome text check (outcome in ('hit', 'miss', 'partly', 'unclear')),
  what_happened text
);
create index if not exists vedic_readings_owner on public.vedic_readings (orcid, created_at desc);
alter table public.vedic_readings enable row level security;
