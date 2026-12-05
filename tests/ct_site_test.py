"""Contrôle du site Cryptotidien+ avec Supabase simulé (réseau coupé ici). Usage : python3 ct_site_test.py <dossier du site>"""
import json, sys, threading, http.server, functools, time
from playwright.sync_api import sync_playwright
SITE = sys.argv[1]
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 8765), functools.partial(http.server.SimpleHTTPRequestHandler, directory=SITE))
threading.Thread(target=srv.serve_forever, daemon=True).start()
URL = "http://127.0.0.1:8765/"
LIB = open("/tmp/sbjs/package/dist/umd/supabase.js").read()
hier = time.strftime("%Y-%m-%dT08:00:00Z", time.gmtime(time.time() - 86400))
LECONS = [{"id": f"m1-l{i}", "mois": 1, "ordre": i, "data": {"titre": f"Leçon numéro {i}", "points": [["Point", "Texte"]], "quiz": [{"q": "Q?", "o": ["a", "b", "c"], "a": 0, "e": "car"}] * 3}} for i in (1, 2, 3)]
PREM = {"analyse": {"titre": "Analyse secrète du jour", "ps": ["p1", "p2"]}, "agenda": [["Lun", "x"], ["Mar", "y"]]}

def run(statut, owner=True):
    errs, calls = [], []
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
        pg = b.new_page()
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.route("https://cdn.jsdelivr.net/**", lambda r: r.fulfill(body=LIB, content_type="application/javascript"))
        def sb(r):
            u = r.request.url; calls.append(u)
            one = "vnd.pgrst.object" in (r.request.headers.get("accept") or "")
            if "/functions/v1/ct-paiement" in u:
                return r.fulfill(json={"url": URL + "?stripe"}, headers={"access-control-allow-origin": "*"})
            if "ct_abonnes" in u: d = {"user_id": "u1", "statut": statut, "debut": hier, "resiliation": False, "fin_periode": None}
            elif "ct_editions" in u: d = {"premium": PREM}
            elif "ct_lecons" in u: d = LECONS
            else: d = {}
            r.fulfill(json=d if (one or not isinstance(d, dict)) else [d], headers={"access-control-allow-origin": "*", "access-control-allow-headers": "*"})
        pg.route("https://cxdcmaguipvztmctxkkh.supabase.co/**", sb)
        pg.goto(URL + ("#proprio-49a574b77bd6" if owner else ""))
        sess = {"access_token": "x", "refresh_token": "y", "expires_in": 3600, "expires_at": int(time.time()) + 3600, "token_type": "bearer",
                "user": {"id": "u1", "email": "ben@test.fr", "user_metadata": {"prenom": "Benjamin"}, "created_at": "2026-12-01T00:00:00Z", "aud": "authenticated"}}
        pg.evaluate("s=>localStorage.setItem('sb-cxdcmaguipvztmctxkkh-auth-token',JSON.stringify(s))", sess)
        pg.goto(URL); pg.wait_for_timeout(800)
        out = {"errs": errs, "html_home": pg.inner_text("body"), "calls": calls, "ls": pg.evaluate("Object.keys(localStorage)")}
        if owner:
            pg.goto(URL + "#premium"); pg.wait_for_timeout(600)
            out["premium"] = pg.inner_text("#prBody")
            if statut != "active":
                pg.click("#prBody [data-sub]"); pg.wait_for_timeout(200)
                pg.click("#mGo"); out["sans_case"] = pg.inner_text("#mErr")
                pg.check("#mRen"); pg.click("#mGo"); pg.wait_for_timeout(800); out["apres_paiement"] = pg.url
        b.close()
    return out

a = run("active")
assert not a["errs"], a["errs"]
assert "bonjour benjamin" in a["html_home"].lower(), "tableau de bord abonné absent"
assert "analyse secrète du jour" in a["premium"].lower() and "leçon numéro 2" in a["premium"].lower(), "contenu abonné ou parcours (J+1 = leçon 2) absent"
n = run("aucun")
assert not n["errs"], n["errs"]
assert "analyse secrète" not in n["premium"].lower() and "réservé aux abonnés" in n["premium"].lower()
assert "Coche la case" in n["sans_case"] and n["apres_paiement"].endswith("?stripe"), (n["sans_case"], n["apres_paiement"])
p = run("active", owner=False)
assert not p["errs"], p["errs"]
assert "2,99" not in p["html_home"] and "bonjour benjamin" not in p["html_home"].lower(), "offre visible au public avant l'ouverture"
print("ok")
srv.shutdown()
