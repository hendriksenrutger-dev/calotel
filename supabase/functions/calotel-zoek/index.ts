// Calotel: zoeken op naam in Open Food Facts.
// Nodig omdat de zoekdienst van Open Food Facts geen verzoeken rechtstreeks uit een browser toestaat.
// Supabase -> Edge Functions -> Deploy a new function -> Via Editor, naam: calotel-zoek. Zet "Verify JWT" UIT:
// de functie controleert zelf of je bent ingelogd en op de lijst staat (is_toegestaan).
const CORS = { 'Access-Control-Allow-Origin': 'https://hendriksenrutger-dev.github.io', 'Access-Control-Allow-Headers': 'authorization, apikey, content-type', 'Access-Control-Allow-Methods': 'GET, OPTIONS' };
const uit = (data: unknown, status = 200) => new Response(JSON.stringify(data), { status, headers: { ...CORS, 'Content-Type': 'application/json' } });

async function zoek(q: string) {
  const u = new URL('https://search.openfoodfacts.org/search');
  u.searchParams.set('q', q); u.searchParams.set('langs', 'nl,en'); u.searchParams.set('page_size', '20');
  u.searchParams.set('fields', 'code,product_name,product_name_nl,brands,nutriments,serving_quantity');
  const r = await fetch(u, { headers: { 'User-Agent': 'Calotel/1.3 (github.com/hendriksenrutger-dev/calotel)' }, signal: AbortSignal.timeout(8000) });
  if (!r.ok) throw new Error('Open Food Facts gaf ' + r.status);
  const hits = (await r.json()).hits; return Array.isArray(hits) ? hits : [];
}

Deno.serve(async (req) => {
  if (req.method === 'OPTIONS') return new Response('ok', { headers: CORS });
  const auth = req.headers.get('authorization') ?? '', apikey = req.headers.get('apikey') ?? '';
  const mag = await fetch(Deno.env.get('SUPABASE_URL') + '/rest/v1/rpc/is_toegestaan', { method: 'POST', headers: { Authorization: auth, apikey, 'Content-Type': 'application/json' }, body: '{}' });
  if (!mag.ok || (await mag.json()) !== true) return uit({ fout: 'geen toegang' }, 401);
  // Alleen gewone woorden: tekens met een betekenis voor de zoekdienst eruit
  const q = (new URL(req.url).searchParams.get('q') ?? '').replace(/[^\p{L}\p{N}%' ]/gu, ' ').replace(/\s+/g, ' ').trim().slice(0, 80);
  if (q.length < 2) return uit({ producten: [] });
  try {
    let l = await zoek(q + ' countries_tags:"en:netherlands"');
    if (!l.length) l = await zoek(q);
    return uit({ producten: l.filter((p: { code?: string }) => p.code) });
  } catch (e) { console.error(e); return uit({ fout: 'Open Food Facts niet bereikbaar' }, 502); }
});
