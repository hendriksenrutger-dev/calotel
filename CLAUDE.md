# Calotel

Eigen app om calorieën te tellen, voor twee personen in één huishouden. Communiceer in het Nederlands, kort en zonder ambtelijke taal.

## Werkwijze
- Eerst overleggen of een mockup laten zien. Pas bouwen als de eigenaar "ga bouwen" of "bouw maar" zegt.
- Wijzigingen via een branch en een pull request.
- De eigenaar werkt op een tablet, in de browser. Geen stappen met een lokale terminal of GitHub Desktop.
- Meld zelf wat een schatting is en wat niet getest is.
- **Deze repo is openbaar.** Geen namen, e-mailadressen, geheime sleutels, logboekgegevens of het NEVO-bestand committen. De namen staan alleen in de database.

## Opbouw
- `index.html`: de hele app in één bestand, gewone JavaScript, geen bouwstap.
- `sw.js`: netwerk eerst, met cache als reserve. Alleen caches met voorvoegsel `calotel-`. Hoeft niet mee te veranderen bij een nieuwe `index.html`.
- Hosting: GitHub Pages vanaf `main`, adres `/calotel/`. Alle apps van de eigenaar delen dezelfde origin en dus localStorage.
- `tests/test.py`: doorloopt de hele app met nagebootste gegevens. Draait in vijf delen tegelijk. Draai dit na elke wijziging en breid het uit bij nieuwe functies.
- `supabase/functions/calotel-zoek`: de eigenaar plaatst deze zelf in Supabase, met "Verify JWT" uit.
- Verhoog `VERSIE` in `index.html` bij elke wijziging.

## Inloggen en data
- Zelfde Supabase-project en login als Cucina (repo `recepten`) en Boodschappen. Gedeelde sessie in localStorage onder `cucina_session`, met `expires_at` in milliseconden. Verander die vorm niet: de andere apps lezen en verversen hem ook.
- Tabellen: `calotel_personen`, `calotel_log`, `calotel_producten`, `calotel_maxima`, `calotel_koppelingen`, `calotel_recepten`, `calotel_nevo`. Toegang via RLS met `public.is_toegestaan()`.
- De tabel `recipes` van Cucina wordt alleen gelezen. Nooit wijzigen vanuit Calotel.
- SQL voert de eigenaar zelf uit in de SQL Editor van Supabase. Nieuwe SQL moet je zonder schade vaker kunnen uitvoeren en staat in `supabase/`.
- Wijzigingen gaan via een wachtrij (`zet`, `wis`, `verwerk`), zodat de app ook zonder internet werkt.
- `calotel_log` bewaart de voedingswaarden per 100 g op het moment van invoeren. Een product later aanpassen verandert het verleden niet. Alleen "Naam aanpassen" werkt ook door in oude regels (`wijzig`, een PATCH via de wachtrij), nooit de waarden.

## Rekenregels
- Ze wegen de **bereide** maaltijd, **per bord**. Geen vraag "is alles op?" en geen totaalgewicht van de pan laten invoeren of onthouden. Daar is bewust voor gekozen.
- Recept: som van de ingrediënten met NEVO, gedeeld door het geschatte gewicht na koken, keer het gewicht op het bord.
- Gewicht na koken: vochtverlies per recept instelbaar (`calotel_recepten.verlies`). Droge pasta en rijst tellen met hun gekookte gewicht, behalve als het vocht al in het recept staat (soep, risotto, lasagne, 200 g water of bouillon of meer).
- Een ingrediënt koppel je één keer (`calotel_koppelingen`) en dat geldt voor alle recepten. AI kiest alleen uit aangeboden NEVO-codes en levert nooit calorieën. Zonder API-sleutel doet de app zelf een voorstel.
- Kruiden en specerijen tellen automatisch niet mee (`KRUID`), behalve vanaf 30 g. Een eigen koppeling gaat altijd voor.
- Komma in een ingrediënt: `ontleed` pakt het eerste deel met een echt productwoord, dus "zachte, ongezouten boter" wordt "ongezouten boter".
- Standaardgewichten (`PER_STUK`, `PER_EENHEID`, `OPNAME`) zijn schattingen.
- Wisselen van persoon staat alleen bij Instellingen, bewust niet op het dagscherm. De keuze blijft op het apparaat bewaard.
- Stuks: `STUKS` kent het gewicht van een ei, banaan, sneetje brood enzovoort (schattingen). Die producten toon en vul je standaard per stuk. Het logboek bewaart altijd grammen. `leesbaar` maakt NEVO-namen alleen voor de weergave leesbaar.
- Keuzes bij de ingrediënten van een recept worden meteen bewaard (`keuzeVast`, `ct_concept`), zodat niemand opnieuw hoeft te beginnen.
- De pijltjes naast de week bladeren alleen. De gekozen dag verandert pas als je op een dag tikt. Een andere dag dan vandaag krijgt een duidelijke melding.
- Vooruit invullen kan tot 14 dagen (`DAGEN_VOORUIT`). Het telt vanzelf mee als die dag er is, zonder vinkje "gegeten". Toekomstige dagen staan niet in de statistieken.
- Maximum per dag: zelf ingevuld, geldt vanaf de dag van wijzigen. Sport telt niet mee.
- Extra waarden per 100 g (`EXTRA`): `verzadigd`, `vezel` en `suiker` in g, `natrium` en `chol` in mg. Leeg betekent onbekend, nooit 0, en dat staat in beeld. Zout is natrium x 2,5. Ontbreekt een waarde bij één ingrediënt, dan is die voor het hele gerecht onbekend.
- Percentages zijn het aandeel in de calorieën (4, 9 en 4 kcal per gram), samen precies 100.
- Statistieken: week is 7 dagen, maand is 30 dagen. Vandaag en dagen zonder invoer tellen niet mee in het gemiddelde.
- Zonder de SQL van 2.0 blijft de app werken en slaat hij verzadigd vet over.
- Mist een oude logboekregel een extra waarde, dan vult `vulRegel` die alleen voor de weergave aan uit NEVO of het product, en alleen als calorieën en macro's nog gelijk zijn. Het logboek zelf verandert niet.
- Maandrapport (`V.rapport`, `RAP`), per persoon en per kalendermaand, via Statistieken. Oordeel over zout (hoogstens 6 g), verzadigd vet (hoogstens 10%), vezels (minstens 30 g, keuze van de eigenaar) en vet (20 tot 40%). Koolhydraten, eiwit, suikers en cholesterol zijn bewust alleen ter informatie: daar is geen vaste of bruikbare grens voor (Gezondheidsraad, juli 2026).
- Eiwit, koolhydraten, vet en verzadigd vet staan in het rapport in grammen per dag én als percentage van de calorieën. Bewust geen persoonlijke doelen per voedingsstof en geen lichaamsgewicht in de app.
- Het rapport oordeelt pas vanaf 10 ingevulde dagen en als een waarde van 90% van de calorieën bekend is. Anders "Onzeker", nooit gokken. Vandaag telt niet mee.
- Op het apparaat blijven alleen de laatste 60 dagen van het logboek bewaard, oudere dagen komen uit Supabase.
- Inspreken (`Spraak`, microfoon naast elke maaltijd): de browser maakt er tekst van, de app zoekt zelf de producten, zonder AI. Wat duidelijk is, komt meteen in het logboek met "Ongedaan maken". Bij twijfel vraagt de app het (`spraakKies`), nooit gokken. Eigen en eerder gegeten producten gaan voor. Gewichten in `SPREEK_GRAM` zijn schattingen. Gerechten uit Cucina doen niet mee, want die weeg je per bord.
- Kopiëren van een eerdere dag (`V.kopie`): je kiest zelf welke producten, eerst is niets aangevinkt. Met pijltjes blader je tot 14 dagen terug, lege dagen worden overgeslagen. De keuze blijft staan over dagen heen. Altijd via de lijst, ook bij één product.

## Bronnen
- NEVO (RIVM): waarden ongewijzigd gebruiken, met bron en versie in beeld. De eigenaar laadt het bestand in via Instellingen. Eén keer per versie is genoeg: andere apparaten halen de tabel zelf uit Supabase (`kijkNevo`). Vraag alleen om inladen als Supabase hem zelf niet heeft (`S.nevoMist`).
- Open Food Facts: barcode via `/api/v2/product`, zoeken op naam alleen na een tik op de knop, niet tijdens het typen. Zoeken loopt via de Edge Function `calotel-zoek`, omdat de oude zoekdienst vaak 503 geeft en de nieuwe geen browser toelaat.
- Namen uit Open Food Facts gaan door `netNaam`: hoofdletterwoorden klein, "Nutri-Score" eruit en alleen hele Engelse namen vertaald (`ENGELS`). Al bewaarde producten blijven zoals ze zijn. NEVO-namen kun je niet aanpassen.

## Stijl
- Indeling en letters van Boodschappen, donkerblauw `#1A3A5C` van Cucina als hoofdkleur, oranje `#E8642A` als accent op het openingsscherm, bruin `#8A4B1E` voor gerechten uit Cucina, rood boven het maximum.
- Bricolage Grotesque voor titels, Instrument Sans voor tekst, Playfair Display en Cormorant Garamond alleen op het openingsscherm.

## Getest door de eigenaar
- Inloggen, opslaan, het echte NEVO-bestand (csv) en een recept uit Cucina werken.
- Versie 1.4: de SQL is uitgevoerd, het echte NEVO-bestand is opnieuw ingeladen en het werkt.
- Versie 1.5: "Naam aanpassen" werkt met de echte Supabase, de namen blijven staan na verversen.
- Versie 1.6: vooruit invullen werkt, en de NEVO-tabel komt op een tweede apparaat vanzelf binnen. Gecontroleerd op beide apparaten.
- Versie 1.7: inspreken met echte spraak werkt op beide apparaten.

## Nog te controleren
- Versie 1.9: kiezen en bladeren bij kopiëren, met de echte Supabase.
- Versie 2.0: `supabase/calotel-2.0.sql` uitvoeren, het NEVO-bestand opnieuw inladen (kolom `FASAT` voor verzadigd vet) en het maandrapport met echte gegevens bekijken.

## Bewust niet gebouwd
Voorraad bijhouden met Boodschappen (te ingewikkeld), koppeling met weegschaal (personen of keuken), verbruikte calorieën, sport, community, meldingen, allergenen.
