"""Doorloopt Calotel in Chrome met een nagebootste Supabase, NEVO-tabel, Open Food Facts en AI.
Geen echte gegevens of verbindingen. Nodig: python3, playwright, openpyxl en Chrome of Chromium.
Draaien: python3 tests/test.py   (elke regel hoort met OK te beginnen; schermafdrukken in /tmp/s_*.png)"""
import os,shutil,subprocess,sys,tempfile
# Zonder argument: deel 1 (basis), 2 (voeding en statistieken), 3 (productnamen en vooruit invullen) , 4 (kiezen bij kopiëren en inspreken) en 5 (maandrapport) tegelijk, elk met een eigen poort en map
if len(sys.argv)<2:
    d=[subprocess.Popen([sys.executable,'-u',__file__,n],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True) for n in '12345']
    uit=[x.communicate()[0] for x in d];print('\n'.join(uit));fout=any(x.returncode for x in d) or 'FOUT' in ''.join(uit);print('NIET GOED' if fout else 'ALLES GOED');sys.exit(fout)
DEEL=sys.argv[1];POORT=8122+int(DEEL);TMP=tempfile.mkdtemp()
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHROME=next((p for p in map(shutil.which,["google-chrome","chromium","chromium-browser"]) if p),None)
import json,re,datetime,openpyxl,zipfile,urllib.parse as U
from playwright.sync_api import sync_playwright
hdr=['NEVO-versie/NEVO-version','Voedingsmiddelgroep','Food group','NEVO-code','Voedingsmiddelnaam/Dutch food name','Engelse naam/Food name','Synoniem','Hoeveelheid/Quantity','ENERCJ (kJ)','ENERCC (kcal)','PROT (g)','PROTPL (g)','FAT (g)','FASAT (g)','CHO (g)','SUGAR (g)','FIBT (g)','NA (mg)','CHORL (mg)']
base=[('Yoghurt halfvolle',46,4,1.5,4.2,''),('Brood volkoren-',235,10,2.5,40,'volkorenbrood'),('Kipfilet rauw',108,23.3,1.6,0,''),('Kipfilet bereid',155,30,4,0,''),('Rijst witte rauw',352,7,.8,78,''),('Rijst witte gekookt',146,3,.3,32,''),('Uien rauw',37,1.2,.1,6,'ui'),('Uien gebakken',90,1.5,5,7,''),('Olie olijf-',900,0,100,0,''),('Olie zonnebloem-',900,0,100,0,''),('Kokosmelk blik',180,1.6,18,3,''),('Knoflook rauw',149,6,.5,28,''),('Tomaten rauw',20,.7,.3,2.9,''),('Aardappelen rauw',82,2,.1,17,''),('Gehakt runder- rauw',230,19,17,0,'rundergehakt'),('Pasta witte ongekookt',354,12,1.8,71,'spaghetti'),('Ei kippen- rauw gem',132,12.3,9.7,.2,''),('Ei kippen- gekookt gem',128,12.3,9.1,.2,''),('Ei kippen- gebakken',220,13,18,.2,''),('Eiwitreep m pinda',506,30,25,30,''),('Eipoeder kippen-',574,46,42,2,''),('Eiwit kippenei rauw',44,10,0,1,''),('Paprika rode rauw',32,1,.3,5,'')]
dec=lambda x:str(x).replace('.',',')
rows=[['NEVO-Online 2025 9.0','1','g',str(i+1),n,'e',syn,'per 100g','1',dec(k),dec(p),'0',dec(f),dec(round(f*.4,2)),dec(c),dec(c/2),'2,5','100','7'] for i,(n,k,p,f,c,syn) in enumerate(base)]
rows+=[['NEVO-Online 2025 9.0','1','g',str(1000+i),f'Testproduct {i}','e','','per 100g','1','100','1','0','1','0,4','20','0','1','10',''] for i in range(1200)]
csv='\n'.join('|'.join('"'+c+'"' for c in r) for r in [hdr]+rows)
open(TMP+'/NEVO2025_v9.0.csv','w',encoding='utf-8').write(csv)
z=zipfile.ZipFile(TMP+'/nevo.zip','w',zipfile.ZIP_DEFLATED);z.writestr('NEVO2025_v9.0_Details.csv','x'*50+'\n'+'|'.join(hdr)+'\n');z.writestr('NEVO2025_v9.0_Recepten_Recipes.csv','a|b\n1|2');z.write(TMP+'/NEVO2025_v9.0.csv','NEVO2025_v9.0.csv');z.close()
wb=openpyxl.Workbook();ws=wb.active;ws.append(hdr)
for r in rows[:150]: ws.append(r[:3]+[int(r[3])]+r[4:9]+[float(x.replace(',','.')) if x else None for x in r[9:]])
wb.save(TMP+'/nevo.xlsx')
DB={t:[] for t in ['log','producten','maxima','koppelingen','recepten','nevo','personen']};geen14=[False];X=['verzadigd','vezel','suiker','natrium','chol'];DB['personen']=[{'id':1,'naam':'Anna'},{'id':2,'naam':'Bram'}]
REC=[{'id':7,'name':'Kipcurry met rijst','category':'kip','nutrition':{'kcal':130,'protein':8,'carbs':14,'fat':4},'ingredients':['400 g kipfilet, in blokjes','300 g rijst','1 blik kokosmelk (400 ml)','2 uien','2 el olijfolie','zout en peper','Voor de garnering:']},{'id':8,'name':'Spaghetti','category':'pasta','nutrition':None,'ingredients':'["500 gr spaghetti","500 g rundergehakt"]'}]
offs=[False];fn=[False];offline=[False];errs=[];ai=[0]
def route(r):
    q=r.request;u=U.urlparse(q.url)
    if u.hostname=='kegpsbtlfnqxrwiaeovc.supabase.co':
        if offline[0]: return r.abort()
        h={'access-control-allow-origin':'*','access-control-allow-headers':'*','access-control-allow-methods':'*'}
        if q.method=='OPTIONS': return r.fulfill(status=200,headers=h)
        if '/auth/' in u.path: return r.fulfill(status=200,headers=h,json={'access_token':'a','refresh_token':'b','expires_in':3600})
        if '/functions/' in u.path: return r.fulfill(status=200 if fn[0] else 404,headers=h,json={'producten':[{'code':'8710400000001','product_name':'Krokante Muesli','brands':['AH'],'nutriments':{}}]})
        t=u.path.split('/')[-1];P=dict(U.parse_qsl(u.query))
        if t=='recipes': return r.fulfill(headers=h,json=REC)
        L=DB[t[8:]]
        if q.method=='GET':
            if 'verzadigd' in P: return r.fulfill(headers=h,json=[{'code':1}] if any(x.get('verzadigd') is not None for x in L) else [])
            o=int(P.get('offset',0));return r.fulfill(headers=h,json=L[o:o+1000])
        if q.method=='POST':
            b=json.loads(q.post_data);b=b if isinstance(b,list) else [b]
            if geen14[0] and any(k in x for x in b for k in (X if geen14[0]==True else ['verzadigd'])): return r.fulfill(status=400,headers=h,json={'code':'PGRST204','message':'Could not find the column'})
            k=P['on_conflict'].split(',')
            for x in b:
                L[:]=[y for y in L if any(y[c]!=x[c] for c in k)];L.append(x)
            return r.fulfill(status=201,headers=h,body='')
        if q.method=='PATCH':
            b=json.loads(q.post_data)
            for x in L:
                if all(str(x.get(k))==v[3:] for k,v in P.items()): x.update(b)
            return r.fulfill(status=204,headers=h)
        if q.method=='DELETE':
            L[:]=[y for y in L if y['id']!=P['id'][3:]];return r.fulfill(status=204,headers=h)
    if 'openfoodfacts' in u.hostname:
        p={'code':'8710400000001','product_name':'Krokante Muesli','brands':'AH','nutriments':{'energy_100g':1736,'proteins_100g':9,'carbohydrates_100g':65,'fat_100g':12,'saturated-fat_100g':4,'fiber_100g':8}}
        if '/api/v2' in u.path:
            return r.fulfill(headers={'access-control-allow-origin':'*'},status=200 if '0001' in u.path else 404,json={'product':p} if '0001' in u.path else {'status':0})
        if offs[0]: return r.fulfill(status=503,body='x')
        return r.fulfill(headers={'access-control-allow-origin':'*'},json={'products':[p,{'code':'12345670','product_name':'Halve <b>data</b>','nutriments':{}}]})
    if u.hostname=='api.anthropic.com':
        h={'access-control-allow-origin':'*','access-control-allow-headers':'*'}
        if q.method=='OPTIONS': return r.fulfill(status=200,headers=h)
        ai[0]+=1;v=json.loads(json.loads(q.post_data)['messages'][0]['content'])
        return r.fulfill(headers=h,json={'content':[{'type':'text','text':json.dumps([{'i':x['i'],'soort':'nevo','code':x['keuzes'][0][0] if x['keuzes'] else None,'gram':None} for x in v])}]})
    if u.hostname!='localhost': return r.abort()
    r.continue_()
import http.server,threading,functools,os
H=functools.partial(http.server.SimpleHTTPRequestHandler,directory=ROOT);H.log_message=lambda*a:None
class Q(http.server.SimpleHTTPRequestHandler):
    def __init__(s,*a,**k): super().__init__(*a,directory=ROOT,**k)
    def log_message(s,*a): pass
srv=http.server.ThreadingHTTPServer(('localhost',POORT),Q);threading.Thread(target=srv.serve_forever,daemon=True).start()
def ok(c,m): print(('OK   ' if c else 'FOUT ')+m)
with sync_playwright() as p:
    b=p.chromium.launch(executable_path=CHROME,args=['--no-sandbox']);c=b.new_context(viewport={'width':390,'height':844},device_scale_factor=1,service_workers='block',locale='nl-NL',timezone_id='Europe/Amsterdam');c.route('**/*',route);g=c.new_page()
    g.on('pageerror',lambda e:errs.append(str(e)));g.goto(f'http://localhost:{POORT}/');g.wait_for_timeout(1000)
    sh=lambda n:g.screenshot(path=f'/tmp/s_{n}.png')
    g.fill('#l-e','test@voorbeeld.nl');g.fill('#l-w','x');g.click('text=Inloggen');g.click('button:has-text("Anna")');g.wait_for_timeout(800)
    ok('Stel een maximum' in g.inner_text('#app'),'inloggen en persoon kiezen')
    nu=datetime.date.today();dg=lambda n:(nu-datetime.timedelta(n)).isoformat()
    def rij(n,gram=100,**k): return dict({'id':f'z{n}-{len(DB["log"])}','persoon':1,'datum':dg(n),'maaltijd':1,'naam':'Testmaaltijd','gram':gram,'kcal':200,'eiwit':10,'koolh':25,'vet':6.6667,'verzadigd':2,'vezel':2,'suiker':5,'natrium':200,'chol':10,'bron':'eigen','bron_id':None,'aangemaakt':dg(n)+'T12:00:00Z'},**k)
    if DEEL=='1':
        g.click('[aria-label=Instellingen]');g.fill('#m1','2000');g.fill('#m2','1800');g.click('[data-a=bewaarMax]')
        for f in [TMP+'/nevo.xlsx',TMP+'/nevo.zip']:
            g.set_input_files('#nevo-bestand',f);g.wait_for_timeout(1500);print('   ',g.inner_text('#toast'),len(DB['nevo']))
        ok(len(DB['nevo'])==1223 and DB['nevo'][2]['koolh'] is not None,'NEVO uit xlsx en zip/csv');sh('inst')
        g.click('[data-a=terug]');g.wait_for_timeout(300)
        g.click('[aria-label="Ontbijt toevoegen"]');g.fill('#q','halfvolle');sh('zoek');g.click('[data-a=kiesItem]');g.fill('#g','180');ok('83 kcal' in g.inner_text('#uitkomst'),'180 g yoghurt = 83 kcal');sh('item');g.click('[data-a=bewaarItem]');g.wait_for_timeout(300)
        ok('1.917' in g.inner_text('#app'),'resterend 1.917')
        # scan via barcode typen
        g.click('[aria-label="Ontbijt toevoegen"]');ok('+ 180 g' in g.inner_text('#uitslag'),'vaak gegeten met vaste hoeveelheid')
        g.click('text=Scannen');g.fill('#scan-code','8710400000001');g.click('#scan-form button');g.wait_for_timeout(400);ok('Krokante Muesli (AH)' in g.inner_text('h1'),'barcode via Open Food Facts');g.fill('#g','40');ok('166 kcal' in g.inner_text('#uitkomst'),'kJ omgerekend: 166 kcal');g.click('[data-a=bewaarItem]');g.wait_for_timeout(300)
        # onbekende barcode
        g.click('[aria-label="Lunch toevoegen"]');g.click('text=Scannen');g.fill('#scan-code','8710400000002');g.click('#scan-form button');g.wait_for_timeout(400)
        g.fill('#f-naam','Kroket');g.fill('#f-kcal','1100');g.click('[data-a=bewaarForm]');ok('kJ' in g.inner_text('#toast'),'kJ-fout afgevangen');g.fill('#f-kcal','220');g.fill('#f-vet','12,5');g.fill('#f-koolh','20');g.fill('#f-eiwit','7');g.click('[data-a=bewaarForm]');g.click('[data-a=bewaarItem]');g.wait_for_timeout(300);ok(DB['producten'][-1]['barcode']=='8710400000002','eigen product met barcode')
        # OFF zoeken + XSS
        g.click('[aria-label="Lunch toevoegen"]');g.fill('#q','muesli x');g.click('[data-a=zoekOff]');g.wait_for_timeout(400);ok('Halve <b>data</b>' in g.inner_text('#uitslag'),'tekst uit Open Food Facts veilig getoond');g.go_back();g.wait_for_timeout(300)
        # recept zonder AI
        g.click('[aria-label="Diner toevoegen"]');g.click('text=Cucina');sh('cucina');g.click('text=Kipcurry met rijst');g.wait_for_timeout(300);print(g.inner_text('.groep'));sh('koppel')
        g.click('[data-a=andere] >> nth=1');g.wait_for_timeout(200);sh('kies');g.fill('#q','rijst witte rauw');g.click('[data-a=kiesItem]');g.wait_for_timeout(300)
        g.click('[data-a=bevestig]');g.wait_for_timeout(300);t=g.inner_text('#app');print([l for l in t.split('\n') if 'per 100' in l])
        kc=400*1.08+300*3.52+400*1.8+220*.37+30*9;w=(400+400+220+30)*.9+300*2.5;print('    verwacht',round(kc/w*100,1))
        g.fill('#b1','450');g.fill('#b2','300');sh('borden');g.click('[data-a=bewaarBorden]');g.wait_for_timeout(400);ok(len([x for x in DB['log'] if x['bron']=='recept'])==2,'gerecht in beide logboeken');sh('dag')
        g.screenshot(path='/tmp/s_dagvol.png',full_page=True)
        # tweede recept met AI-sleutel
        g.evaluate("localStorage.setItem('cucina_anthropic_key','k')");g.click('[aria-label="Snacks toevoegen"]');g.click('text=Cucina');g.click('.rij:has-text("Spaghetti")');g.wait_for_timeout(600);ok(ai[0]==1 and 'Pasta witte' in g.inner_text('.groep') and 'Rundergehakt' in g.inner_text('.groep'),'AI-koppeling');g.go_back();g.wait_for_timeout(200);g.go_back();g.wait_for_timeout(200)
        # bewerken, verwijderen, ongedaan
        g.click('.rij:has-text("Yoghurt")');g.click('[data-a=verwijder]');g.wait_for_timeout(300);n=len(DB['log']);g.click('#toast button');g.wait_for_timeout(300);ok(len(DB['log'])==n+1,'verwijderen en ongedaan maken')
        # offline
        offline[0]=True;g.click('.rij:has-text("Kroket")');g.click('[data-x=gram]');g.fill('#g','110');g.click('[data-a=bewaarItem]');g.wait_for_timeout(400);ok('1 nog niet' in g.inner_text('#status'),'offline bewaard');offline[0]=False;g.evaluate("dispatchEvent(new Event('online'))");g.wait_for_timeout(400);ok(any(x['gram']==110 for x in DB['log']),'daarna verstuurd')
        # Bram, morgen-kopie
    
        W=lambda n:(g.click('[aria-label=Instellingen]'),g.click(f'.pil:has-text("{n}")'),sh('inst11'),g.click('[data-a=terug]'),g.wait_for_timeout(300))
        ok('Bram' not in g.inner_text('#app'),'geen namen op dagscherm');W('Bram');ok('maximaal 1.800' in g.inner_text('#app'),'wisselen via Instellingen');g.reload();g.wait_for_timeout(1500);ok('maximaal 1.800' in g.inner_text('#app'),'keuze blijft na herladen');W('Anna');sh('dag11')
        y=(datetime.date.today()-datetime.timedelta(1)).isoformat()
        for x in DB['log']: x['datum']=y
        g.reload();g.wait_for_timeout(1500);g.click('[data-a=kopieer]');g.wait_for_timeout(200);g.click('[data-a=kopieAlles]');g.click('[data-a=kopieKlaar]');g.wait_for_timeout(400);ok(len([x for x in DB['log'] if x['datum']>y])==2,'ontbijt van gisteren gekopieerd');sh('kopie')
        g.click('[aria-label="Week terug"]');ok('niet vandaag' not in g.inner_text('#app'),'pijltje bladert alleen, dag blijft vandaag');sh('week');g.click('.week button >> nth=3');ok('niet vandaag' in g.inner_text('#app'),'duidelijke melding op andere dag');sh('andere');g.click('text=Naar vandaag')
        # eieren
        g.click('[aria-label="Lunch toevoegen"]');g.fill('#q','ei');sh('ei');print('   ',g.inner_text('#uitslag').split('\n')[1:4]);g.click('.rij .n >> nth=0');sh('ei1');ok(g.input_value('#g')=='1','ei standaard 1 stuk');g.click('[aria-label=Meer]');ok(g.input_value('#g')=='2','plus 1 ei');g.click('[data-a=bewaarItem]');g.wait_for_timeout(300);ok(DB['log'][-1]['gram']==100 and '2 eieren' in g.inner_text('#app'),'2 eieren = 100 g in logboek')
        # concept bewaard
        DB['koppelingen'].clear();g.evaluate("localStorage.removeItem('cucina_anthropic_key')");g.reload();g.wait_for_timeout(1500);g.click('[aria-label="Diner toevoegen"]');g.click('text=Cucina');g.click('.rij:has-text("Kipcurry")');g.wait_for_timeout(200);g.fill('[data-ing="3"]','333');g.click('[data-a=andere] >> nth=0');g.fill('#q','kipfilet bereid');g.click('[data-a=kiesItem]');g.wait_for_timeout(300);g.reload();g.wait_for_timeout(1500)
        g.click('[aria-label="Diner toevoegen"]');g.click('text=Cucina');g.click('.rij:has-text("Kipcurry")');g.wait_for_timeout(300);ok(g.input_value('[data-ing="3"]',timeout=3000)=='333' and 'Kipfilet bereid' in g.inner_text('.groep'),'keuzes bewaard na afsluiten');g.go_back();g.wait_for_timeout(200);g.go_back();g.wait_for_timeout(200)
        # race: opslaan tijdens verversen
        g.evaluate("laad()");g.click('[aria-label="Snacks toevoegen"]');g.click('[data-a=snel] >> nth=0');n=g.evaluate("D.log.length");g.wait_for_timeout(1200);ok(g.evaluate("D.log.length")==n,'niets kwijt bij verversen')
        # oude zoekdienst stuk, geen functie
        offs[0]=True;g.click('[aria-label="Snacks toevoegen"]');g.fill('#q','muesli z');g.click('[data-a=zoekOff]');g.wait_for_timeout(2500);ok('Scan de barcode' in g.inner_text('#toast'),'nette melding als zoeken niet lukt');fn[0]=True;g.click('[data-a=zoekOff]');g.wait_for_timeout(600);ok('Krokante Muesli' in g.inner_text('#uitslag'),'zoeken via Supabase-functie');g.go_back();g.wait_for_timeout(200)
        g.set_viewport_size({'width':340,'height':700});ok(g.evaluate("document.documentElement.scrollWidth<=innerWidth"),'past op smal scherm')
        print(g.evaluate("""['500 gr spaghetti','4 eieren','1 1/2 el olie','½ ui','2-3 teentjes knoflook','2 blikken tomatenblokjes à 400 g','1 blik mais (300 g)','snufje zout','1,5 l water','400 ml groentebouillon','2 grote courgettes','olijfolie','250 g spekjes'].map(t=>{const o=ontleed(t);return [o.naam,o.sleutel,standaardGram(o)].join(' / ')}).join('\\n')"""))
        print(g.evaluate('''['150 g zachte, ongezouten boter','400 g kipfilet, in blokjes','3 grote, rijpe tomaten','zoete aardappel, geschild','verse koriander','koriander en peterselie (ter garnering)','1 bosje basilicum','100 g basilicum','basilicum en mozzarella','2 tl gerookt paprikapoeder','1 tl komijn, gemalen','snufje zout','2 tl kerriepoeder','handje peterselie, fijngehakt','gedroogde oregano','kruidenboter','1 rode peper','2 takjes tijm','200 g spinazie','scheutje melk'].map(t=>{const o=ontleed(t);return t+' => '+o.naam+(isKruid(o)||GEEN.test(norm(o.naam))?'  [telt niet mee]':'')}).join('\\n')'''))
    elif DEEL=='2':
        g.click('[aria-label=Instellingen]');g.set_input_files('#nevo-bestand',TMP+'/nevo.zip');g.wait_for_timeout(1500);ok(len(DB['nevo'])==1223 and DB['nevo'][0]['vezel']==2.5 and DB['nevo'][0]['verzadigd']==.6 and DB['nevo'][-1]['chol'] is None,'NEVO met extra waarden, leeg blijft onbekend');g.go_back();g.wait_for_timeout(300)
        # voeding en statistieken (1.4)
        g.set_viewport_size({'width':390,'height':844})
        DB['log'].clear();DB['maxima'][:]=[{'persoon':1,'vanaf':dg(200),'kcal':2000}]
        for n,gr in [(1,900),(2,1100),(3,1000),(0,300),(20,800),(90,500)]: DB['log'].append(rij(n,gr))
        DB['log'].append(rij(0,100,naam='Oude muesli',verzadigd=None,vezel=None,suiker=None,natrium=None,chol=None))
        g.reload();g.wait_for_timeout(1800);t=g.inner_text('#voeding');print('   ',t.replace('\n',' | '))
        ok('6 g' in t and '1,5 g' in t and '30 mg' in t,'vezels, zout en cholesterol opgeteld');ok(all(x in t for x in ['50%','30%','20%']),'percentages van de calorieën');ok('van Oude muesli' in t,'onbekende waarden gemeld')
        g.screenshot(path='/tmp/s_voeding.png',full_page=True);g.click('[aria-label=Statistieken]');t=g.inner_text('#app')
        ok('2.000' in t.split('kcal gemiddeld')[0] and '2 van de 3 dagen' in t,'weekgemiddelde zonder vandaag en lege dagen, precies op het maximum telt als binnen');ok(g.locator('.staaf').count()==4 and g.locator('.staaf.rd').count()==1,'staven en rood boven maximum');g.screenshot(path='/tmp/s_stat.png',full_page=True)
        g.click('text=Maand');ok('1.900' in g.inner_text('.groot') and g.locator('.graf button').count()==30,'maand');g.click(f'[data-a=statDag][data-x="{dg(20)}"]');ok('1.600 kcal' in g.inner_text('#app'),'dag aantikken');g.screenshot(path='/tmp/s_maand.png',full_page=True)
        for _ in range(3): g.click('[aria-label=Eerder]')
        g.wait_for_timeout(600);ok(g.locator('.staaf').count()==1 and 'opgehaald' not in g.inner_text('#app'),'oudere periode wordt bijgeladen')
        g.click('.graf button:has(.staaf)');g.click('text=Open dag');g.wait_for_timeout(400);ok('niet vandaag' in g.inner_text('#app') and 'Testmaaltijd' in g.inner_text('#app'),'dag openen vanuit statistieken');g.click('text=Naar vandaag')
        g.click('[aria-label="Ontbijt toevoegen"]');g.fill('#q','halfvolle');g.click('[data-a=kiesItem]');g.click('[data-a=pasAan]');ok(g.input_value('#f-vezel')=='2,5' and g.input_value('#f-zout')=='0,25','extra waarden in formulier')
        g.fill('#f-naam','Eigen yoghurt');g.fill('#f-vezel','');g.fill('#f-zout','0,13');g.click('[data-a=bewaarForm]');g.wait_for_timeout(300);x=DB['producten'][-1];ok(x['vezel'] is None and x['natrium']==52 and x['chol']==7,'leeg blijft onbekend, zout wordt natrium');g.click('[data-a=bewaarItem]');g.wait_for_timeout(300);ok(DB['log'][-1]['natrium']==52 and DB['log'][-1]['vezel'] is None,'extra waarden in logboek')
        ok(g.evaluate("(()=>{const r={id:99,name:'Test',category:'',ingredients:[]},o=(c,g)=>({naam:'x',soort:'nevo',bron_id:String(c),g});const a=rekenRecept(r,[o(1,100),o(2,100)]),b=rekenRecept(r,[o(1,100),o(1000,100)]);return a.chol>7&&a.vezel>2.5&&b.chol===null&&b.vezel>0})()"),'recept met en zonder onbekende waarde')
        ok(g.evaluate("(()=>{const v=vanOff({code:'1',product_name:'a',nutriments:{salt_100g:1,cholesterol_100g:0.02,fiber_100g:0}});return v.natrium===400&&v.chol===20&&v.vezel===0&&v.suiker===null})()"),'Open Food Facts: eenheden en onbekend')
        for w in (390,340):
            g.set_viewport_size({'width':w,'height':700});g.click('[aria-label=Statistieken]')
            for k in ('Week','Maand'): g.click(f'.tabs >> text={k}');ok(g.evaluate("document.documentElement.scrollWidth<=innerWidth"),f'statistieken passen op {w} breed, {k}')
            g.screenshot(path=f'/tmp/s_stat{w}.png',full_page=True);g.go_back();g.wait_for_timeout(200)
        # ander apparaat heeft nog de oude NEVO-tabel
        g.evaluate("localStorage.setItem('ct_nevo',JSON.stringify(nevo.map(({verzadigd,...r})=>r)))");g.reload();g.wait_for_timeout(2500);ok(g.evaluate("nevo.some(n=>n.verzadigd!=null)"),'NEVO ververst op ander apparaat')
        # merkproduct van voor 1.4
        g.evaluate("localStorage.removeItem('ct_aangevuld2')");DB['producten'].append({'id':'8710400000001','barcode':'8710400000001','naam':'Krokante Muesli','merk':'AH','kcal':415,'eiwit':9,'koolh':65,'vet':12,**{k:None for k in X},'portie':None,'herkomst':'off'});n=len(DB['log']);g.reload();g.wait_for_timeout(3000);ok(DB['producten'][-1]['vezel']==8 and DB['producten'][-1]['verzadigd']==4 and DB['producten'][-1]['kcal']==415 and len(DB['log'])==n,'oud merkproduct aangevuld, logboek gelijk')
        # app al bijgewerkt, SQL van 1.4 nog niet uitgevoerd
        geen14[0]='2.0'
        g.click('[aria-label="Snacks toevoegen"]');g.fill('#q','halfvolle');g.click('[data-a=snel] >> nth=0');g.wait_for_timeout(600);ok('verzadigd' not in DB['log'][-1] and DB['log'][-1]['vezel']==2.5 and g.evaluate('wachtrij.length')==0,'zonder SQL van 2.0 blijven de andere waarden bewaard')
        geen14[0]=True
        for l in DB.values():
            for x in l:
                for k in X: x.pop(k,None)
        g.evaluate("localStorage.removeItem('ct_nevo')");g.reload();g.wait_for_timeout(2500);n=len(DB['log']);g.click('[aria-label="Snacks toevoegen"]');g.fill('#q','halfvolle');g.click('[data-a=snel] >> nth=0');g.wait_for_timeout(600)
        ok(len(DB['log'])==n+1 and 'vezel' not in DB['log'][-1] and g.evaluate('wachtrij.length')==0,'zonder SQL gaat er niets verloren');ok('calotel-2.0.sql' in g.inner_text('#voeding'),'melding dat de SQL nog moet')
        g.click('[aria-label=Instellingen]');g.set_input_files('#nevo-bestand',TMP+'/nevo.zip');g.wait_for_timeout(1500);ok('calotel-2.0.sql' in g.inner_text('#toast'),'NEVO inladen zonder SQL geeft duidelijke melding');g.go_back();g.wait_for_timeout(200)
    elif DEEL=='3':
        g.click('[aria-label=Instellingen]');g.set_input_files('#nevo-bestand',TMP+'/nevo.zip');g.wait_for_timeout(1500);ok(len(DB['nevo'])==1223 and DB['nevo'][0]['vezel']==2.5 and DB['nevo'][0]['verzadigd']==.6 and DB['nevo'][-1]['chol'] is None,'NEVO met extra waarden, leeg blijft onbekend');g.go_back();g.wait_for_timeout(300)
        DB['producten'].append({'id':'8710400000001','barcode':'8710400000001','naam':'Krokante Muesli','merk':'AH','kcal':415,'eiwit':9,'koolh':65,'vet':12,'vezel':8,'suiker':None,'natrium':None,'chol':None,'portie':None,'herkomst':'off'})
        # nette namen en naam aanpassen (1.5)
        namen=[('ch MEUIGE SMEERKAAS -NATUREL- Volromig NUTRI-SCORE','Ch meuige smeerkaas naturel Volromig'),('Milk','Melk'),('Semi-skimmed milk','Halfvolle melk'),('HALFVOLLE MELK','Halfvolle melk'),('AH KIP EN BROOD','AH kip en brood'),('Krokante Muesli Naturel','Krokante Muesli Naturel'),('Milk Shake Banaan','Milk Shake Banaan'),('Nutri-Score B Crackers','Crackers'),('Nutri-score Appelmoes','Appelmoes'),('NUTRI-SCORE','NUTRI-SCORE'),('Appel- en perensap','Appel- en perensap'),('iChoc puur','iChoc puur'),('KitKat','KitKat'),('M&M\'s','M&M\'s'),('7UP','7UP'),('VITAMINE B12 TABLETTEN','Vitamine B12 tabletten'),('','')]
        mis=[(a,g.evaluate('a=>netNaam(a)',a),b) for a,b in namen];mis=[m for m in mis if m[1]!=m[2]];ok(not mis,'nette productnamen '+str(mis))
        pr=DB['producten'][-1];oud=dict(pr)
        for n,wie in [(0,1),(0,2),(150,1)]: DB['log'].append(rij(n,naam='Krokante Muesli (AH)',bron='product',bron_id=pr['id'],persoon=wie))
        ander=json.dumps([x for x in DB['log'] if x['bron_id']!=pr['id']]);g.reload();g.wait_for_timeout(1500)
        g.click('.rij:has-text("Krokante Muesli")');g.click('text=Naam aanpassen');g.fill('#n-naam',' ');g.click('[data-a=bewaarNaam]');ok('Vul een naam in' in g.inner_text('#toast'),'lege naam kan niet')
        g.screenshot(path='/tmp/s_naam.png');g.fill('#n-naam',"Opa's <b>muesli</b>");offline[0]=True;g.click('[data-a=bewaarNaam]');g.wait_for_timeout(400);ok(g.inner_text('h1')=="Opa's <b>muesli</b> (AH)",'nieuwe naam meteen in beeld, veilig getoond');g.screenshot(path='/tmp/s_naamitem.png');g.go_back();g.wait_for_timeout(300);ok("Opa's" in g.inner_text('#app') and 'Krokante' not in g.inner_text('#app'),'naam aangepast zonder internet')
        offline[0]=False;g.evaluate("dispatchEvent(new Event('online'))");g.wait_for_timeout(600);w=[x for x in DB['log'] if x['bron_id']==pr['id']]
        ok(len(w)==3 and all(x['naam']=="Opa's <b>muesli</b> (AH)" and x['kcal']==200 for x in w),'naam in alle logboekregels, ook oude en van de ander, waarden gelijk');ok(json.dumps([x for x in DB['log'] if x['bron_id']!=pr['id']])==ander,'andere regels ongemoeid')
        nw=next(x for x in DB['producten'] if x['id']==pr['id']);ok({**nw,'naam':0}=={**oud,'naam':0} and g.evaluate('wachtrij.length')==0,'alleen de naam van het product veranderd')
        g.click('[aria-label="Lunch toevoegen"]');g.fill('#q','halfvolle');g.click('.rij:has-text("NEVO") .n');ok(g.locator('text=Naam aanpassen').count()==0,'NEVO-namen blijven staan');g.go_back();g.wait_for_timeout(200);g.go_back();g.wait_for_timeout(200)
        # NEVO op een ander apparaat: melding verdwijnt vanzelf
        oudeN="localStorage.setItem('ct_nevo',JSON.stringify(nevo.map(({verzadigd,...r})=>r)))"
        def opnieuw(js): g.evaluate(js);g.reload();g.wait_for_selector('[aria-label=Instellingen]',state='attached');g.evaluate("A.inst()")
        offline[0]=True;opnieuw(oudeN);g.wait_for_timeout(700);t=g.inner_text('#app');ok('wordt bijgewerkt' in t and 'opnieuw in bij' not in t,'zonder internet niet vragen om opnieuw in te laden');offline[0]=False
        g.fill('#m1','1950');g.evaluate('laad()');g.wait_for_timeout(1500);t=g.inner_text('#app');ok('wordt bijgewerkt' not in t and 'opnieuw in bij' not in t and g.input_value('#m1')=='1950','melding verdwijnt vanzelf, ingevuld maximum blijft staan')
        opnieuw("localStorage.removeItem('ct_nevo')");g.wait_for_timeout(1500);ok('1.223 producten' in g.inner_text('#app'),'nieuw apparaat haalt tabel vanzelf op')
        bew=[dict(x) for x in DB['nevo']]
        for x in DB['nevo']: x['verzadigd']=None
        opnieuw(oudeN);g.wait_for_timeout(1500);ok('opnieuw in bij' in g.inner_text('#app'),'wel vragen als de tabel in Supabase oud is')
        DB['nevo'].clear();opnieuw("localStorage.removeItem('ct_nevo')");g.wait_for_timeout(1500);ok('Nog niet ingeladen' in g.inner_text('#app'),'wel vragen als de tabel er niet is')
        g.set_input_files('#nevo-bestand',TMP+'/nevo.zip');g.wait_for_timeout(1500);ok('1.223 producten' in g.inner_text('#nevo-deel') and len(DB['nevo'])==1223,'inladen werkt nog');g.go_back();g.wait_for_timeout(300)
        # vooruit invullen (1.6)
        DB['log'].clear();DB['maxima'][:]=[{'persoon':1,'vanaf':dg(200),'kcal':2000}];DB['log'].append(rij(0,300));g.reload();g.wait_for_timeout(1500)
        def naardag(n):
            k=f'.week [data-a=dag][data-x="{dg(-n)}"]'
            while not g.locator(k).count(): g.click('[aria-label="Week vooruit"]')
            return g.locator(k)
        ok(naardag(1).locator('.stip').count()==0,'geen stipje op lege dag');naardag(1).click();t=g.inner_text('#app');ok('Morgen, ' in t and 'Je plant voor' in t and '0 kcal gepland' in t and 'gegeten' not in t and 'niet vandaag' not in t,'morgen openen met duidelijke melding')
        g.click('[data-a=kopieer]');ok('Lunch kopiëren' in g.inner_text('#app') and 'Vandaag' in g.inner_text('#app'),'kopiëren van vandaag');g.click('[data-a=kopieAlles]');g.click('[data-a=kopieKlaar]');g.wait_for_timeout(300);g.click('[aria-label="Ontbijt toevoegen"]');g.fill('#q','halfvolle');g.click('.rij:has-text("NEVO") .n');g.fill('#g','180');g.click('[data-a=bewaarItem]');g.wait_for_timeout(400)
        m=[x for x in DB['log'] if x['datum']==dg(-1)];ok(len(m)==2 and '683 kcal gepland' in g.inner_text('#app'),'morgen ingevuld en opgeslagen');g.evaluate("document.querySelector('#toast').hidden=true");g.screenshot(path='/tmp/s_plan.png',full_page=True)
        g.click('text=Naar vandaag');t=g.inner_text('#app');ok('600 kcal gegeten' in t and 'Je plant' not in t,'vandaag telt planning niet mee');ok(naardag(1).locator('.stip').count()==1,'stipje op geplande dag');g.screenshot(path='/tmp/s_stip.png')
        ok(naardag(14).is_enabled(),'14 dagen vooruit kan')
        g.evaluate("S.week=plusDagen(vandaag(),15);render()");ok(g.locator(f'.week [data-x="{dg(-15)}"][data-a=dag]').is_disabled() and g.locator('[aria-label="Week vooruit"]').is_disabled(),'15 dagen vooruit kan niet')
        g.evaluate("k=>{const e=$('#kal');e.value=k;e.dispatchEvent(new Event('change',{bubbles:true}))}",dg(-15));ok(g.evaluate('S.dag')==dg(0),'kalender niet verder dan 14 dagen');g.evaluate("k=>{const e=$('#kal');e.value=k;e.dispatchEvent(new Event('change',{bubbles:true}))}",dg(-3));ok(g.evaluate('S.dag')==dg(-3),'vooruit via de kalender')
        g.click('[aria-label=Statistieken]');ok(g.locator('.staaf').count()==1 and g.locator('[aria-label=Later]').is_disabled(),'planning niet in statistieken');g.go_back();g.wait_for_timeout(200)
        g.reload();g.wait_for_timeout(1500);naardag(1).click();ok('683 kcal gepland' in g.inner_text('#app'),'planning blijft na herladen')
        g.set_viewport_size({'width':340,'height':700});ok(g.evaluate("document.documentElement.scrollWidth<=innerWidth"),'planning past op smal scherm')
    elif DEEL=='4':
        g.click('[aria-label=Instellingen]');g.set_input_files('#nevo-bestand',TMP+'/nevo.zip');g.wait_for_timeout(1500);ok(len(DB['nevo'])==1223 and DB['nevo'][0]['vezel']==2.5 and DB['nevo'][0]['verzadigd']==.6 and DB['nevo'][-1]['chol'] is None,'NEVO met extra waarden, leeg blijft onbekend');g.go_back();g.wait_for_timeout(300)
        # kiezen bij kopiëren (1.8)
        vdk=lambda:sorted((x['naam'],x['gram']) for x in DB['log'] if x['datum']==dg(0))
        SN=[('Appel',135),('Noten',25),('Koffie',150),('Chocola',20),('Rijstwafel',16)]+[(f'Snack {i}',10) for i in range(7)]
        DB['log'][:]=[rij(1,w,id=f'k{i}',maaltijd=3,naam=n) for i,(n,w) in enumerate(SN)]+[rij(1,50,id='o1',maaltijd=0,naam='Havermout'),rij(1,77,id='p2',maaltijd=3,naam='Andermans snack',persoon=2)]
        g.reload();g.wait_for_timeout(1500);KS='[data-a=kopieer][data-x="3"]';g.click('[data-a=kopieer][data-x="0"]');g.click('[data-a=kopieAlles]');g.click('[data-a=kopieKlaar]');g.wait_for_timeout(300);ok(vdk()==[('Havermout',50)] and g.locator('.week').count()==1,'ontbijt gekopieerd');ok(g.locator('[data-a=kopieer][data-x="1"]').count()==0,'geen kopieerknop zonder eerdere dag')
        g.click(KS);t=g.inner_text('#app');ok('Snacks kopiëren' in t and 'Gisteren' in t and g.locator('.kiesrij').count()==12 and 'Andermans' not in t and g.locator('[aria-checked=true]').count()==0 and g.locator('[data-a=kopieKlaar]').is_disabled() and len(vdk())==1,'keuzelijst, nog niets gekozen of toegevoegd')
        for n in ['Appel','Koffie','Noten','Noten']: g.click(f'.kiesrij:has-text("{n}")')
        ok('2 toevoegen, 570 kcal' in g.inner_text('[data-a=kopieKlaar]'),'aantal en calorieën op de knop '+g.inner_text('[data-a=kopieKlaar]'));bb=g.locator('[data-a=kopieKlaar]').bounding_box();ok(bb['y']+bb['height']<=g.viewport_size['height'],'knop blijft in beeld bij lange lijst');g.screenshot(path='/tmp/s_kopiekies.png')
        g.click('[data-a=kopieKlaar]');g.wait_for_timeout(400);ok(vdk()==[('Appel',135),('Havermout',50),('Koffie',150)] and g.locator('.week').count()==1,'alleen de gekozen snacks '+str(vdk()));ok(len([x for x in DB['log'] if x['datum']==dg(1)])==14,'gisteren blijft gelijk')
        g.click('#toast button');g.wait_for_timeout(300);ok(vdk()==[('Havermout',50)],'kopie ongedaan maken');g.click(KS);g.click('.kiesrij:has-text("Appel")');g.click('[data-a=kopieKlaar]');g.wait_for_timeout(400)
        g.click(KS);ok(g.locator('.kiesrij:has-text("staat er al")').count()==1 and g.locator('#toast').is_hidden(),'later nog kiezen, met label staat er al');g.screenshot(path='/tmp/s_kopiekies2.png');g.click('[data-a=kopieAlles]');ok(g.locator('[aria-checked=true]').count()==11 and 'Niets kiezen' in g.inner_text('#app'),'alles kiezen slaat over wat er al staat');g.set_viewport_size({'width':340,'height':700});ok(g.evaluate("document.documentElement.scrollWidth<=innerWidth"),'keuzelijst past op smal scherm');g.set_viewport_size({'width':390,'height':844})
        g.click('[data-a=terug]');g.wait_for_timeout(300);ok(len(vdk())==2,'teruggaan kopieert niets')
        # bladeren naar eerdere dagen (1.9)
        DB['log'][:]=[rij(1,135,id='a1',maaltijd=3,naam='Appel'),rij(1,25,id='a2',maaltijd=3,naam='Noten'),rij(4,120,id='b1',maaltijd=3,naam='Banaan'),rij(4,16,id='b2',maaltijd=3,naam='Rijstwafel'),rij(14,30,id='c1',maaltijd=3,naam='Koek'),rij(15,30,id='d1',maaltijd=3,naam='Te oud'),rij(2,30,id='e1',maaltijd=3,naam='Andermans snack',persoon=2)]
        g.reload();g.wait_for_timeout(1300);g.click(KS);VO='[aria-label="Eerdere dag"]';NA='[aria-label="Latere dag"]';ok(g.locator(NA).is_disabled(),'begint bij de laatste dag');g.click('.kiesrij:has-text("Appel")');g.click('.kiesrij:has-text("Noten")');g.click(VO);t=g.inner_text('#app')
        ok('Banaan' in t and 'Andermans' not in t and 'Ook gekozen van een andere dag: Appel en Noten.' in t,'lege dagen overgeslagen, keuze blijft');g.click('.kiesrij:has-text("Banaan")');ok('3 toevoegen, 560 kcal' in g.inner_text('[data-a=kopieKlaar]'),'knop telt alle dagen op');g.screenshot(path='/tmp/s_bladeren.png');g.set_viewport_size({'width':340,'height':700});ok(g.evaluate("document.documentElement.scrollWidth<=innerWidth"),'bladeren past op smal scherm');g.set_viewport_size({'width':390,'height':844})
        g.click('[data-a=kopieAlles]');g.click('[data-a=kopieAlles]');ok('2 toevoegen' in g.inner_text('[data-a=kopieKlaar]'),'niets kiezen geldt alleen voor deze dag');g.click('.kiesrij:has-text("Banaan")');g.click(VO);ok('Koek' in g.inner_text('#app') and g.locator(VO).is_disabled(),'niet verder dan 14 dagen');g.click(NA);g.click(NA);ok(g.locator('[aria-checked=true]').count()==2,'terugbladeren toont de keuze')
        g.click('[data-a=kopieKlaar]');g.wait_for_timeout(400);ok(vdk()==[('Appel',135),('Banaan',120),('Noten',25)],'van twee dagen gekopieerd '+str(vdk()));g.click('#toast button');g.wait_for_timeout(400);ok(vdk()==[] and len(DB['log'])==7,'in een keer ongedaan gemaakt')
        # inspreken (1.7): de spraakdienst van de browser is nagebootst
        g.add_init_script("""window.ZEG=null;window.SpeechRecognition=class{start(){window.REC=this;setTimeout(()=>{const z=window.ZEG;if(z===null)return;if(z[0]==='!')this.onerror({error:z.slice(1)});else if(z){const h=z.split(' ').slice(0,2).join(' ');this.onresult({results:[[{transcript:h}]]});this.onresult({results:[[{transcript:h}],[{transcript:z}]]})}this.onend()},60)}stop(){this.onend()}abort(){this.onend()}}""")
        P=lambda i,n,m,k: {'id':i,'barcode':None,'naam':n,'merk':m,'kcal':k,'eiwit':5,'koolh':5,'vet':5,**{z:None for z in X},'portie':None,'herkomst':'off'}
        DB['producten'][:]=[P('s','Smeuïge smeerkaas naturel','AH',250),P('y','Halfvolle yoghurt','De Zaanse Hoeve',42),P('m','Krokante Muesli Naturel','AH',415),P('c','Volkoren crackers met zaden','AH',400),P('k','Halfvolle melk','Melkunie',48)]
        DB['log'][:]=[rij(1,180,naam='Halfvolle yoghurt (De Zaanse Hoeve)',bron='product',bron_id='y')];DB['maxima'][:]=[{'persoon':1,'vanaf':dg(200),'kcal':2000}]
        g.reload();g.wait_for_timeout(1500)
        ont=lambda t:g.evaluate("t=>spraakOntleed(t).map(o=>[o.naam,o.gram,o.aantal,o.eenheid])",t)
        gev=[('Volkoren boterham met 15 gram smeerkaas naturel',[['volkoren brood',None,1,'snee'],['smeerkaas naturel',15,15,'']]),('twee eieren en een snee brood',[['eieren',None,2,''],['brood',None,1,'snee']]),('180 gram yoghurt 40 gram muesli',[['yoghurt',180,180,''],['muesli',40,40,'']]),('smeerkaas 15 gram yoghurt 100 gram',[['smeerkaas',15,15,''],['yoghurt',100,100,'']]),('ik heb honderdtachtig gram yoghurt gegeten',[['yoghurt',180,180,'']]),('anderhalve boterham en twee en een half ei',[['brood',None,1.5,'snee'],['ei',None,2.5,'']]),('een half glas melk',[['melk',None,.5,'glas']]),('een glas melk, een banaan.',[['melk',None,1,'glas'],['banaan',None,1,'']]),('0,5 liter melk',[['melk',500,.5,'']]),('15g kaas',[['kaas',15,15,'']]),('crackers met zaden',[['crackers met zaden',None,None,'']]),('20 gram 48 plus kaas',None),('gegeten',[])]
        mis=[(t,ont(t),v) for t,v in gev if v is not None and ont(t)!=v];ok(not mis,'zinnen ontleed '+str(mis))
        def zeg(t,m='Ontbijt'): g.evaluate('t=>{window.ZEG=t}',t);g.click(f'[aria-label="{m} inspreken"]');g.wait_for_timeout(450)
        vd=lambda:[(x['naam'],x['gram'],x['maaltijd']) for x in DB['log'] if x['datum']==dg(0)]
        ok(g.locator('[data-a=mic]').count()==4,'microfoon bij elke maaltijd');g.evaluate('ZEG=null');g.click('[aria-label="Ontbijt inspreken"]');g.wait_for_timeout(200);g.screenshot(path='/tmp/s_mic.png');g.click('text=Annuleren');ok(g.locator('#spraak').is_hidden() and not vd(),'annuleren')
        zeg('Volkoren boterham met 15 gram smeerkaas naturel');ok(vd()==[('Volkorenbrood',35,0),('Smeuïge smeerkaas naturel (AH)',15,0)],'boterham met smeerkaas meteen bij ontbijt '+str(vd()));ok('Bij ontbijt' in g.inner_text('#toast') and '1 snee' in g.inner_text('#toast'),'melding wat erbij staat');g.screenshot(path='/tmp/s_micna.png')
        g.click('#toast button');g.wait_for_timeout(300);ok(not vd(),'alles ongedaan maken')
        zeg('yoghurt en 40 gram muesli','Lunch');ok(vd()==[('Halfvolle yoghurt (De Zaanse Hoeve)',180,1),('Krokante Muesli Naturel (AH)',40,1)],'eigen producten en laatste hoeveelheid '+str(vd()));DB['log'][:]=DB['log'][:1];g.reload();g.wait_for_timeout(1300)
        zeg('een glas melk en twee eieren','Diner');t=g.inner_text('#app');ok(vd()==[('Halfvolle melk (Melkunie)',200,2)] and 'Welke bedoel je?' in t and 'Al toegevoegd' in t and 'Ei gekookt' in t,'zekere erbij, over het ei een vraag');g.screenshot(path='/tmp/s_vraag.png')
        g.click('.rij:has-text("Ei gekookt")');g.wait_for_timeout(400);ok(vd()[1:]==[('Ei gekookt',100,2)] and 'Bij diner' in g.inner_text('#toast') and g.locator('.week').count()==1,'keuze toegevoegd en terug naar de dag '+str(vd()))
        zeg('blurp','Snacks');ok('Niets gevonden' in g.inner_text('#app'),'onbekend product: vraag');g.fill('#vq','tomaten');g.click('.rij:has-text("Tomaten")');g.wait_for_timeout(300);ok(vd()[-1][0].startswith('Tomaten'),'ander woord typen')
        zeg('muesli','Snacks');ok('Hoeveel gram' in g.inner_text('#app'),'hoeveelheid vragen als die onbekend is');g.fill('#vg','30');g.click('[data-a=vraagGram]');g.wait_for_timeout(300);ok(vd()[-1]==('Krokante Muesli Naturel (AH)',30,3),'hoeveelheid ingevuld')
        n=len(vd());zeg('blurp en blarp','Snacks');g.click('text=Overslaan');ok('blarp' in g.input_value('#vq'),'volgende vraag');g.go_back();g.wait_for_timeout(300);ok(len(vd())==n and g.evaluate('S.spraak')is None,'teruggaan voegt niets toe')
        zeg('!not-allowed');ok('toestemming' in g.inner_text('#toast'),'geen toegang tot microfoon');zeg('!network');ok('internet' in g.inner_text('#toast'),'geen internet');zeg('');ok('niets gehoord' in g.inner_text('#toast'),'niets gehoord')
        zeg('<img src=x onerror=alert(1)>');ok(g.locator('#app img').count()==0,'gehoorde tekst veilig getoond');g.go_back();g.wait_for_timeout(300)
        g.set_viewport_size({'width':340,'height':700});ok(g.evaluate("document.documentElement.scrollWidth<=innerWidth"),'microfoon past op smal scherm')
        g.add_init_script("delete window.SpeechRecognition;Object.defineProperty(window,'SpeechRecognition',{value:undefined});Object.defineProperty(window,'webkitSpeechRecognition',{value:undefined})");g.reload();g.wait_for_timeout(1000);ok(g.locator('[data-a=mic]').count()==0 and g.locator('[data-a=voegtoe]').count()==4,'zonder spraak in de browser geen knop')
    else:
        g.click('[aria-label=Instellingen]');g.set_input_files('#nevo-bestand',TMP+'/nevo.zip');g.wait_for_timeout(1500);ok(len(DB['nevo'])==1223 and DB['nevo'][0]['vezel']==2.5 and DB['nevo'][0]['verzadigd']==.6 and DB['nevo'][-1]['chol'] is None,'NEVO met extra waarden, leeg blijft onbekend');g.go_back();g.wait_for_timeout(300)
        # maandrapport (2.0). Gerekend vanaf de vorige hele maand, zodat de test op elke datum hetzelfde doet
        def mnd(k):
            a=nu.year*12+nu.month-1-k;return f'{a//12}-{a%12+1:02d}'
        def M(k,d,gram=1000,**o): return rij(0,gram,**{'id':f'm{k}-{d}-{len(DB["log"])}','datum':f'{mnd(k)}-{d:02d}',**o})
        vul=lambda:(g.evaluate('localStorage.removeItem("ct_data")'),g.reload(),g.wait_for_timeout(1300),g.click('[aria-label=Statistieken]'),g.click('[data-a=rapport]'),g.wait_for_timeout(700))
        blok=lambda k:g.inner_text(f'[data-a=rapPunt][data-x={k}]')
        DB['maxima'][:]=[{'persoon':1,'vanaf':'2020-01-01','kcal':2000}]
        # 12 dagen van 2.000 kcal: zout 7,5 g, vezels 20 g, vet 30%, verzadigd 12%. De maand ervoor was slechter.
        W=dict(natrium=300,verzadigd=2.6667,naam='Hoofdmaaltijd')
        DB['log'][:]=[M(1,d,**W) for d in range(1,13)]+[M(2,d,**{**W,'natrium':360,'vezel':1.5}) for d in range(1,13)]+[M(3,d,**{**W,'natrium':400}) for d in range(1,5)]+[M(1,d,persoon=2,natrium=4000) for d in range(1,13)]
        vul();t=g.inner_text('#app');g.screenshot(path='/tmp/s_rapport.png',full_page=True)
        ok('1 van de 4 is goed' in t and '12 van de' in t and '2.000 kcal per dag' in t and '12 van de 12 dagen binnen je maximum' in t,'samenvatting van de vorige maand');ok('Let op zout en verzadigd vet' in t and 'Eet meer vezels' in t and 'Wel al beter dan in' in t and 'zout en vezels' in t.split('Wel al beter')[1],'gewone taal en vergelijking')
        ok('7,5 g' in blok('natrium') and 'Te veel' in blok('natrium') and '9 g' in blok('natrium'),'zout, andere persoon telt niet mee');ok('27 g, 12%' in blok('verzadigd') and 'Te veel' in blok('verzadigd'),'verzadigd vet');ok('20 g' in blok('vezel') and 'Te weinig' in blok('vezel'),'vezels');ok('67 g, 30%' in blok('vet') and 'Goed' in blok('vet'),'vet')
        ok('250 g, 50%' in blok('koolh') and '100 g, 20%' in blok('eiwit') and '100 mg' in blok('chol') and all(w not in blok(k) for k in ('koolh','eiwit','chol','suiker') for w in ('Goed','Te ')),'ter informatie, zonder oordeel')
        DB['log'].append(M(1,13,500,natrium=1200,naam='Zoute soep',kcal=40));vul();g.click('[data-a=rapPunt][data-x=natrium]');g.wait_for_timeout(600);t=g.inner_text('#app');g.screenshot(path='/tmp/s_rappunt.png',full_page=True)
        ok('Hoofdmaaltijd' in t and 'Zoute soep' in t and '86%' in t and '14%' in t,'waar het zout vandaan komt');ok('Op 0 van de 13 dagen zat je goed' in t and g.locator('.rapm>div').count()==2,'dagen binnen de grens, alleen maanden met genoeg dagen')
        g.go_back();g.wait_for_timeout(200)
        for k,a,b_ in (('eiwit','g gemiddeld per dag','20% van je calorieën'),('vet','30% van je calorieën','g per dag')):
            g.click(f'[data-a=rapPunt][data-x={k}]');g.wait_for_timeout(200);x=re.sub(r'\s+',' ',g.inner_text('#app')).replace('30 %','30%');ok(a in x and b_ in x,f'grammen en percentage bij {k}');g.go_back();g.wait_for_timeout(200)
        g.click('[aria-label="Vorige maand"]');g.click('[aria-label="Vorige maand"]');g.wait_for_timeout(500);t=g.inner_text('#app');ok('Nog te weinig dagen' in t and '4 van de' in t and g.locator('.chip').count()==0,'te weinig dagen: geen oordeel');g.click('[aria-label="Vorige maand"]');g.wait_for_timeout(300);ok('niets ingevuld' in g.inner_text('#app'),'lege maand')
        # onbekende waarden: niet gokken, wel aanvullen uit dezelfde bron
        DB['log'][:]=[M(1,d,**{**W,'verzadigd':1,'vezel':4}) for d in range(1,13)]+[M(1,d,**{**W,'verzadigd':None,'vezel':None,'natrium':None,'naam':'Onbekend','bron_id':None}) for d in range(1,7)]
        vul();t=g.inner_text('#app');ok('Onzeker' in blok('verzadigd') and 'Bekend van 66%' in blok('verzadigd') and 'Nog niet te beoordelen' in t,'te veel onbekend: geen oordeel over verzadigd vet');ok('Goed' in blok('vezel'),'genoeg vezels blijft goed, ook als er iets onbekend is')
        n0=DB['nevo'][0];NV=dict(naam='Yoghurt halfvolle',bron='nevo',bron_id='1',kcal=46,eiwit=4,vet=1.5,koolh=4.2,verzadigd=None)
        DB['log'][:]=[M(1,d,**NV) for d in range(1,13)];vul();ok('Onzeker' not in blok('verzadigd') and DB['log'][0]['verzadigd'] is None,'oude regel aangevuld uit NEVO, logboek gelijk')
        for x in DB['log']: x['kcal']=50
        vul();ok('Onzeker' in blok('verzadigd'),'niet aangevuld als het product is veranderd')
        for w in (390,340):
            g.set_viewport_size({'width':w,'height':700});ok(g.evaluate("document.documentElement.scrollWidth<=innerWidth"),f'rapport past op {w} breed');g.click('[data-a=rapPunt][data-x=vezel]');g.wait_for_timeout(300);ok(g.evaluate("document.documentElement.scrollWidth<=innerWidth"),f'detail past op {w} breed');g.go_back();g.wait_for_timeout(200)
        # eigen product met verzadigd vet, en opslag op het apparaat
        ok(g.evaluate("(()=>{const o={persoon:1,datum:'2020-01-01',maaltijd:0,id:'oud'};D.log.push(o);bewaar();const r=!lees('ct_data',{log:[]}).log.some(x=>x.id==='oud');D.log=D.log.filter(x=>x!==o);return r})()"),'oude dagen vullen de opslag van het apparaat niet')
        ok(g.evaluate("kolommen([['NEVO-code','Voedingsmiddelnaam','ENERCC (kcal)','PROT (g)','FAT (g)','FAMSCIS (g)','FASAT (g)','CHO (g)']]).k.verzadigd===6"),'juiste NEVO-kolom voor verzadigd vet')
    ok(not errs,'geen paginafouten '+str(errs));b.close()
