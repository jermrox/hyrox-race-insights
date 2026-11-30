-- HYROX RDU · Supabase schema
-- Run once in Supabase → SQL Editor. Safe to re-run: every statement is idempotent.
-- Row Level Security is on for every table; the browser only ever uses the public "anon" key.

-- ───────────────────────── Profiles ─────────────────────────
create table if not exists public.profiles (
  id uuid primary key references auth.users (id) on delete cascade,
  display_name text,
  is_admin boolean not null default false,
  created_at timestamptz not null default now()
);
alter table public.profiles enable row level security;

create or replace function public.is_admin() returns boolean
language sql stable security definer set search_path = public as $$
  select coalesce((select is_admin from public.profiles where id = auth.uid()), false);
$$;

drop policy if exists "profiles: read own" on public.profiles;
create policy "profiles: read own" on public.profiles for select using (id = auth.uid() or public.is_admin());
drop policy if exists "profiles: update own name" on public.profiles;
create policy "profiles: update own name" on public.profiles for update using (id = auth.uid())
  with check (id = auth.uid() and is_admin = (select p.is_admin from public.profiles p where p.id = auth.uid()));

-- New sign-ups get a profile row automatically.
create or replace function public.handle_new_user() returns trigger
language plpgsql security definer set search_path = public as $$
begin
  insert into public.profiles (id, display_name)
  values (new.id, coalesce(new.raw_user_meta_data ->> 'display_name', split_part(new.email, '@', 1)))
  on conflict (id) do nothing;
  return new;
end $$;
drop trigger if exists on_auth_user_created on auth.users;
create trigger on_auth_user_created after insert on auth.users for each row execute function public.handle_new_user();

-- ───────────────────────── Leads (sign-ups & enquiries) ─────────────────────────
create table if not exists public.leads (
  id bigint generated always as identity primary key,
  email text not null check (email ~* '^[^@\s]+@[^@\s]+\.[^@\s]+$' and length(email) <= 254),
  name text check (length(name) <= 120),
  interest text not null default 'newsletter' check (interest in ('newsletter', 'find-a-club', 'race-coaching', 'gym-owner', 'other')),
  gym_id text check (length(gym_id) <= 64),
  message text check (length(message) <= 2000),
  source_page text check (length(source_page) <= 200),
  created_at timestamptz not null default now()
);
alter table public.leads enable row level security;
drop policy if exists "leads: anyone can submit" on public.leads;
create policy "leads: anyone can submit" on public.leads for insert to anon, authenticated with check (true);
drop policy if exists "leads: admins read" on public.leads;
create policy "leads: admins read" on public.leads for select using (public.is_admin());

-- ───────────────────────── Athletes: favourite clubs & saved races ─────────────────────────
create table if not exists public.favorites (
  user_id uuid not null references auth.users (id) on delete cascade default auth.uid(),
  gym_id text not null check (length(gym_id) <= 64),
  created_at timestamptz not null default now(),
  primary key (user_id, gym_id)
);
alter table public.favorites enable row level security;
drop policy if exists "favorites: own rows" on public.favorites;
create policy "favorites: own rows" on public.favorites for all using (user_id = auth.uid()) with check (user_id = auth.uid());

create table if not exists public.saved_races (
  id bigint generated always as identity primary key,
  user_id uuid not null references auth.users (id) on delete cascade default auth.uid(),
  race_id text not null check (length(race_id) <= 120),
  race_label text check (length(race_label) <= 160),
  category text check (length(category) <= 40),
  athlete_name text not null check (length(athlete_name) <= 160),
  total_seconds integer check (total_seconds between 0 and 36000),
  splits jsonb,
  note text check (length(note) <= 1000),
  created_at timestamptz not null default now(),
  unique (user_id, race_id, category, athlete_name)
);
alter table public.saved_races enable row level security;
drop policy if exists "saved_races: own rows" on public.saved_races;
create policy "saved_races: own rows" on public.saved_races for all using (user_id = auth.uid()) with check (user_id = auth.uid());

-- ───────────────────────── Gym owners: claims & listing edits ─────────────────────────
create table if not exists public.gym_claims (
  id bigint generated always as identity primary key,
  user_id uuid not null references auth.users (id) on delete cascade default auth.uid(),
  gym_id text not null check (length(gym_id) <= 64),
  gym_name text check (length(gym_name) <= 160),
  role text check (length(role) <= 80),
  contact_phone text check (length(contact_phone) <= 40),
  evidence text check (length(evidence) <= 1000),
  status text not null default 'pending' check (status in ('pending', 'approved', 'rejected')),
  created_at timestamptz not null default now(),
  reviewed_at timestamptz,
  unique (user_id, gym_id)
);
alter table public.gym_claims enable row level security;
drop policy if exists "claims: owner reads own, admin reads all" on public.gym_claims;
create policy "claims: owner reads own, admin reads all" on public.gym_claims for select using (user_id = auth.uid() or public.is_admin());
drop policy if exists "claims: owner submits pending" on public.gym_claims;
create policy "claims: owner submits pending" on public.gym_claims for insert with check (user_id = auth.uid() and status = 'pending');
drop policy if exists "claims: admin reviews" on public.gym_claims;
create policy "claims: admin reviews" on public.gym_claims for update using (public.is_admin()) with check (public.is_admin());

create or replace function public.owns_gym(g text) returns boolean
language sql stable security definer set search_path = public as $$
  select exists (select 1 from public.gym_claims c where c.gym_id = g and c.user_id = auth.uid() and c.status = 'approved');
$$;

-- Owner edits are layered on top of the scraped listing by the website.
create table if not exists public.gym_overrides (
  gym_id text primary key check (length(gym_id) <= 64),
  description text check (length(description) <= 2000),
  phone text check (length(phone) <= 40),
  website text check (website ~* '^https?://' and length(website) <= 300),
  instagram text check (length(instagram) <= 60),
  booking_url text check (booking_url ~* '^https?://' and length(booking_url) <= 300),
  prices jsonb check (prices is null or jsonb_typeof(prices) = 'array'),
  deals jsonb check (deals is null or jsonb_typeof(deals) = 'array'),
  hours jsonb check (hours is null or jsonb_typeof(hours) = 'object'),
  updated_by uuid references auth.users (id) default auth.uid(),
  updated_at timestamptz not null default now()
);
alter table public.gym_overrides enable row level security;
drop policy if exists "overrides: public read" on public.gym_overrides;
create policy "overrides: public read" on public.gym_overrides for select using (true);
drop policy if exists "overrides: approved owner writes" on public.gym_overrides;
create policy "overrides: approved owner writes" on public.gym_overrides for insert with check (public.owns_gym(gym_id) or public.is_admin());
drop policy if exists "overrides: approved owner updates" on public.gym_overrides;
create policy "overrides: approved owner updates" on public.gym_overrides for update using (public.owns_gym(gym_id) or public.is_admin()) with check (public.owns_gym(gym_id) or public.is_admin());

create or replace function public.touch_updated_at() returns trigger language plpgsql as $$
begin new.updated_at = now(); new.updated_by = auth.uid(); return new; end $$;
drop trigger if exists gym_overrides_touch on public.gym_overrides;
create trigger gym_overrides_touch before update on public.gym_overrides for each row execute function public.touch_updated_at();

-- ───────────────────────── Listing analytics and featured listings ─────────────────────────
-- Anonymous, cookie-free counts of what visitors do on each club's listing: page views, taps on the
-- club's own links (website, booking, call, directions, socials) and questions sent. Owners see their
-- own club's numbers in the owner portal; nothing here identifies a visitor.
create table if not exists public.club_events (
  id bigint generated always as identity primary key,
  gym_id text not null check (length(gym_id) <= 64),
  kind text not null check (kind in ('view', 'click', 'lead')),
  target text check (length(target) <= 40),
  page text check (length(page) <= 40),
  created_at timestamptz not null default now()
);
create index if not exists club_events_gym_time on public.club_events (gym_id, created_at desc);
alter table public.club_events enable row level security;
drop policy if exists "club_events: anyone can record" on public.club_events;
create policy "club_events: anyone can record" on public.club_events for insert to anon, authenticated with check (true);
drop policy if exists "club_events: owners and admins read" on public.club_events;
create policy "club_events: owners and admins read" on public.club_events for select using (public.owns_gym(gym_id) or public.is_admin());

-- Totals for one club over the last N days, for its approved owner or an admin.
create or replace function public.club_stats(g text, days int default 30)
returns table (kind text, target text, n bigint)
language sql stable security definer set search_path = public as $$
  select e.kind, coalesce(e.target, ''), count(*) from public.club_events e
  where e.gym_id = g and e.created_at > now() - make_interval(days => least(greatest(days, 1), 365))
    and (public.owns_gym(g) or public.is_admin())
  group by 1, 2;
$$;

-- Clubs on a paid or promotional placement. Only admins can add or change rows; everyone can read
-- them so the site can show a "Featured" label and list featured clubs first.
create table if not exists public.featured_listings (
  gym_id text primary key check (length(gym_id) <= 64),
  tier text not null default 'featured' check (tier in ('featured', 'partner')),
  starts_on date not null default current_date,
  ends_on date,
  note text check (length(note) <= 300),
  created_at timestamptz not null default now()
);
alter table public.featured_listings enable row level security;
drop policy if exists "featured: public reads current" on public.featured_listings;
create policy "featured: public reads current" on public.featured_listings for select using (starts_on <= current_date and (ends_on is null or ends_on >= current_date) or public.is_admin());
drop policy if exists "featured: admins manage" on public.featured_listings;
create policy "featured: admins manage" on public.featured_listings for all using (public.is_admin()) with check (public.is_admin());

-- Owners can read the questions visitors sent to their own club.
drop policy if exists "leads: owners read their club" on public.leads;
create policy "leads: owners read their club" on public.leads for select using (gym_id is not null and public.owns_gym(gym_id));

-- ───────────────────────── Grants ─────────────────────────
grant usage on schema public to anon, authenticated;
grant insert on public.leads to anon, authenticated;
grant select on public.gym_overrides to anon, authenticated;
grant select, insert, update, delete on public.favorites, public.saved_races to authenticated;
grant select, insert on public.gym_claims to authenticated;
grant update on public.gym_claims to authenticated;
grant select, insert, update on public.gym_overrides to authenticated;
grant select, update on public.profiles to authenticated;
grant select on public.leads to authenticated;
grant insert on public.club_events to anon, authenticated;
grant select on public.club_events to authenticated;
grant select on public.featured_listings to anon, authenticated;
grant insert, update, delete on public.featured_listings to authenticated;
grant execute on function public.club_stats(text, int) to authenticated;
revoke execute on function public.club_stats(text, int) from public, anon;
