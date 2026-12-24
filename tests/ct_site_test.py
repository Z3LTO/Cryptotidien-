"""Contrôle du site Cryptotidien (gratuit, sans compte). Usage : python3 tests/ct_site_test.py <dossier du site>"""
import functools, http.server, re, sys, threading
from playwright.sync_api import sync_playwright

class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass

srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(H, directory=sys.argv[1]))
threading.Thread(target=srv.serve_forever, daemon=True).start()
URL = f"http://127.0.0.1:{srv.server_port}/"
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
    pg = b.new_page(viewport={"width": 360, "height": 780})
    errs, dehors = [], []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.on("request", lambda r: None if r.url.startswith((URL, "data:")) else dehors.append(r.url))
    texte = ""
    for h in ("", "indicateurs", "outils"):
        pg.goto(URL + "#" + h); pg.wait_for_timeout(700)
        texte += pg.inner_text("body")
        assert pg.evaluate("document.documentElement.scrollWidth") <= 360, f"#{h} déborde sur téléphone"
    assert pg.inner_text("#cvR").strip() and pg.inner_text("#txR").strip(), "outils muets"
    pg.goto(URL + "#"); pg.wait_for_timeout(400)
    fin = pg.inner_text("#coPrix")
    pg.evaluate("()=>{const r=document.getElementById('jours');r.value=0;r.dispatchEvent(new Event('input'))}")
    assert fin != pg.inner_text("#coPrix"), "la courbe des matins ne réagit pas"
    pg.click("#infos a >> nth=2"); pg.wait_for_timeout(900)
    assert abs(pg.locator("#art3").bounding_box()["y"]) < 200, "le lien ne mène pas à l'article"
    pg.goto(URL + "mentions-legales.html"); texte += pg.inner_text("body")
    b.close()
srv.shutdown()
assert not errs, errs
assert not dehors, f"service tiers contacté : {dehors}"
m = re.search(r"abonn[ée]|2,99|cryptotidien\+|leçon|point formation|4 infos|mon compte", texte, re.I)
assert not m, f"reste de l'ancienne offre : {m.group(0)}"
print("ok")
