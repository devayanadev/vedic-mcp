-- Let vedic_users hold a Google identity ("google:<subject id>") too.
-- Existing rows already match the new rule, so nothing is rewritten.
alter table public.vedic_users drop constraint if exists vedic_users_identity_check;
alter table public.vedic_users add constraint vedic_users_identity_check
  check (orcid ~ '^(\d{4}-\d{4}-\d{4}-\d{3}[\dX]|github:[1-9]\d{0,19}|google:\d{1,255})$');
