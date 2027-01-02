-- Calotel 2.0: verzadigd vet per 100 g, voor het maandrapport. De kolommen van 1.4 staan er voor de zekerheid ook bij.
-- Supabase -> SQL Editor -> plakken -> Run. Vaker uitvoeren kan geen kwaad: bestaande gegevens blijven staan.
-- Leeg (null) betekent: onbekend. Natrium en cholesterol staan in mg, de rest in gram.
alter table public.calotel_log       add column if not exists verzadigd numeric, add column if not exists vezel numeric, add column if not exists suiker numeric, add column if not exists natrium numeric, add column if not exists chol numeric;
alter table public.calotel_producten add column if not exists verzadigd numeric, add column if not exists vezel numeric, add column if not exists suiker numeric, add column if not exists natrium numeric, add column if not exists chol numeric;
alter table public.calotel_nevo      add column if not exists verzadigd numeric, add column if not exists vezel numeric, add column if not exists suiker numeric, add column if not exists natrium numeric, add column if not exists chol numeric;
notify pgrst, 'reload schema';
