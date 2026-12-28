"""Genera el PDF de incidencias.html y lo entrega a Apps Script."""
import base64, functools, http.server, json, os, threading, urllib.request
from playwright.sync_api import sync_playwright

Handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=".")
Handler.log_message = lambda *a: None
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 8000), Handler)
threading.Thread(target=srv.serve_forever, daemon=True).start()

with sync_playwright() as p:
    b = p.chromium.launch()
    cx = b.new_context(viewport={"width": 1366, "height": 768}, locale="es-PE", timezone_id="America/Lima")
    cx.add_init_script("localStorage.setItem('eopnp_logged','true')")
    g = cx.new_page()
    g.goto("http://127.0.0.1:8000/incidencias.html")
    g.wait_for_function("window.avance && window.avance.length > 1", timeout=60000)
    g.wait_for_timeout(2000)
    datos = g.evaluate("""() => {
      const R = resumen(), a = window.avance, u = a[a.length-1], p = a[a.length-2], i = a[0];
      const f = d => new Date(Math.round((d-25569)*864e5)).toLocaleDateString('es-PE',{day:'2-digit',month:'2-digit',year:'numeric',timeZone:'UTC'});
      return {corte: f(u.d), inc: u.n, antF: f(p.d), ant: p.n, iniF: f(i.d), ini: i.n, tot: R.tot, pen: R.pen.length};
    }""")
    g.click("#resBtn")
    with g.expect_download(timeout=90000) as d:
        g.get_by_role("button", name="PDF").first.click()
    pdf = open(d.value.path(), "rb").read()
    b.close()
srv.shutdown()

destino = os.environ.get("INFORME_URL")
if not destino:
    open("informe.pdf", "wb").write(pdf)
    print(json.dumps(datos), len(pdf))
else:
    cuerpo = json.dumps({"clave": os.environ["INFORME_CLAVE"], "prueba": os.environ.get("PRUEBA") != "false",
                         "datos": datos, "pdf": base64.b64encode(pdf).decode()}).encode()
    r = urllib.request.urlopen(urllib.request.Request(destino, cuerpo, {"Content-Type": "application/json"}), timeout=180)
    res = r.read().decode()
    print(res)
    if not res.startswith("OK"):
        raise SystemExit(1)
