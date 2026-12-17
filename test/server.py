from http.server import BaseHTTPRequestHandler, HTTPServer

registered = False
NAV = '<meta name="viewport" content="width=device-width"><a href="/">Beranda</a> <a href="/jelajahi">Jelajahi</a> <a href="/masuk">Masuk</a> <a href="/logout">Keluar</a>'
FORM = '<form method="post"><input type="email" name="email"><input type="password" name="password"><button type="submit">{}</button></form>'


class Handler(BaseHTTPRequestHandler):
    def send(self, body):
        self.send_response(200)
        self.send_header("content-type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write((NAV + body).encode())

    def go(self, to, cookie=None):
        self.send_response(302)
        self.send_header("location", to)
        self.send_header("content-length", "0")
        if cookie:
            self.send_header("set-cookie", cookie)
        self.end_headers()

    def do_POST(self):
        global registered
        self.rfile.read(int(self.headers["content-length"]))
        if self.path == "/daftar":
            registered = True
            return self.go("/masuk")
        self.go("/profil", "sid=1; Path=/") if registered else self.go("/masuk")

    def do_GET(self):
        user = "sid=1" in self.headers.get("cookie", "")
        if self.path == "/masuk":
            return self.send(FORM.format("Masuk") + '<a href="/daftar">Daftar</a>')
        if self.path == "/daftar":
            return self.send(FORM.format("Daftar"))
        if self.path == "/profil":
            return self.send("<h1>Profil</h1>") if user else self.go("/masuk")
        self.send("<h1>Aksesibilitas nyata</h1>" + ('<a href="/profil">Profil</a>' if user else ""))


HTTPServer(("localhost", 4321), Handler).serve_forever()
