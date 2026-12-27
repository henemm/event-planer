import json, os, re
from playwright.async_api import expect
from test_oberflaeche import *  # noqa
from test_oberflaeche import versionen, helfer_dienst, NACHSEHEN, FRAGE_HELFER, warte_bis_wartet, helfer_bereit
from paula import texte
A = os.environ["ZIEL"]
K = texte.KATALOGE["de"]
DAT = {15:"25. Dezember",14:"23. Dezember",13:"16. Dezember",12:"16. Dezember",11:"16. Dezember",10:"9. Dezember",9:"9. Dezember",8:"8. Dezember",7:"8. Dezember",6:"8. Dezember"}
def punkte(n):
    r=[];k=1
    while f"app.notiz.{n}.punkt.{k}" in K: r.append(K[f"app.notiz.{n}.punkt.{k}"]);k+=1
    return r
async def test_entwurf(versionen):
    seite, ausliefern = versionen
    k = seite.context
    if k.browser.browser_type.name != "chromium": return
    ausliefern("Ginster-Turm", notizen={16:{"de":("Probe-Satz",["Probe-Punkt"]),"en":("x",["y"])}})
    await seite.evaluate(NACHSEHEN); await warte_bis_wartet(seite)
    url = seite.url
    await seite.close()                      # App geschlossen, nichts angetippt
    import asyncio; await asyncio.sleep(2)
    s = await k.new_page(); await s.goto(url)
    await expect(s.locator("#titel")).to_have_text("Weihnachtstage"); await helfer_bereit(s)
    await asyncio.sleep(3)
    print("LAEUFT", await s.evaluate(FRAGE_HELFER, "laeuft"), "HINWEIS SICHTBAR", await s.locator("#neu").is_visible())
    await s.screenshot(path=A+"/heute-hell.png")
    satz, p = K["app.notiz.15.satz"], punkte(15)
    await s.evaluate("""([satz,p])=>{const n=document.querySelector('#neu');document.querySelector('#neuTitel').textContent='Aktualisiert: Ginster-Turm';
      document.querySelector('#neuSatz').textContent=satz;const b=document.createElement('button');b.className='neu-mehr';b.textContent='Mehr erfahren';document.querySelector('#neuMehr').after(b);
      document.querySelector('#neuSpaeter').hidden=true;document.querySelector('#neuSpaeter').style.display='none';document.querySelector('#neuLaden').textContent='OK';n.hidden=false}""",[satz,p])
    await s.screenshot(path=A+"/a-hinweis-hell.png")
    await s.evaluate("document.querySelector('#neu').hidden=true")
    await s.click("#meBtn"); await expect(s.locator("#versionKnopf")).to_be_visible(); await asyncio.sleep(1)
    await s.evaluate("""()=>{document.querySelector('#version').textContent='Version Ginster-Turm · 25.12.2026';const k=document.querySelector('#versionKnopf');
      const b=document.createElement('button');b.className='btn quiet';b.id='wasneu';b.textContent='Was ist neu';b.style.marginRight='10px';k.before(b);b.scrollIntoView({block:'end'});
      const d=document.querySelector('#dlg');d.scrollTop=d.scrollHeight;d.querySelectorAll('*').forEach(e=>{if(e.scrollHeight>e.clientHeight+2)e.scrollTop=e.scrollHeight})}""")
    await s.screenshot(path=A+"/a-einstellungen-hell.png")
    await s.locator('#dlg [data-seite="sprache"]').click(); await asyncio.sleep(.5)
    g={}
    for n in range(15,5,-1): g.setdefault(DAT[n],[]).append([K[f"app.notiz.{n}.satz"],punkte(n)])
    await s.evaluate("""g=>{const d=document.querySelector('#dlg'),h=d.querySelector('h2'),f=d.querySelector('.foot');h.textContent='Was ist neu';
      const w=document.createElement('div');for(const [t,l] of Object.entries(g)){const x=document.createElement('div');x.className='lb trenner';x.textContent=t;w.append(x);
      for(const [s,p] of l){const b=document.createElement('p');b.style.cssText='margin:8px 0 2px;font-weight:600';b.textContent=s;const u=document.createElement('ul');u.style.cssText='margin:0 0 12px;padding-left:1.2em;color:var(--muted);font-size:.9rem';
      for(const q of p){const i=document.createElement('li');i.textContent=q;u.append(i)}w.append(b,u)}}
      const eltern=f.parentElement;[...eltern.children].forEach(c=>{if(c!==f&&!c.contains(h))c.remove()});f.before(w);
      d.scrollTop=0;d.querySelectorAll('*').forEach(e=>e.scrollTop=0)}""",g)
    await s.screenshot(path=A+"/a-liste-hell.png")
