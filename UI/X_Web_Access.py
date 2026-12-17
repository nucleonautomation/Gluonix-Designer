"""Gluonix browser transport identity, HTTP routing and session admission."""

from datetime import datetime, timedelta, timezone
from hashlib import sha256
from http.cookies import CookieError, SimpleCookie
import ipaddress
import os
from pathlib import Path
import ssl
import tempfile
from urllib.parse import urlsplit
import warnings

def _Identity(Window):
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import ec
    Hosts = {"localhost", "::1", "127.0.0.1", Window._IP, *Window._Certificate_Hosts}
    Names = sorted(Hosts.difference({"", "::", "0.0.0.0"}))
    Alternatives = []
    for Host in Names:
        try:
            Address = ipaddress.ip_address(Host)
        except ValueError:
            Alternatives.append(x509.DNSName(Host))
        else:
            Alternatives.append(x509.IPAddress(Address))
    # Generated keys belong exclusively to this application, even with a shared certificate directory.
    Directory = Path(Window._Certificate_Path or Path.home()/".gluonix"/"tls")
    Directory.mkdir(exist_ok=True, parents=True, mode=0o700)
    Name = "gluonix-" + sha256("\0".join(Names).encode()).hexdigest()[:24]
    Bundle = Directory / (Name + ".pem")
    Now = datetime.now(timezone.utc)
    if Bundle.is_symlink() or Bundle.resolve().parent != Directory.resolve():
        raise ValueError("Invalid local certificate path")
    if Bundle.is_file():
        Existing = x509.load_pem_x509_certificate(Bundle.read_bytes())
        if Existing.not_valid_after_utc > Now + timedelta(days=14):
            return Bundle
    Subject = x509.Name([x509.NameAttribute(x509.NameOID.COMMON_NAME, "localhost")])
    Private = ec.generate_private_key(ec.SECP256R1())
    Builder = x509.CertificateBuilder().issuer_name(Subject).subject_name(Subject)
    Builder = Builder.serial_number(x509.random_serial_number()).public_key(Private.public_key())
    Builder = Builder.not_valid_before(Now - timedelta(minutes=5)).not_valid_after(Now + timedelta(days=365))
    Builder = Builder.add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
    Certificate = Builder.add_extension(x509.SubjectAlternativeName(Alternatives), critical=False).sign(Private, hashes.SHA256())
    Descriptor, Temporary = tempfile.mkstemp(dir=Directory)
    try:
        with os.fdopen(Descriptor, "wb") as Output:
            Output.write(Certificate.public_bytes(serialization.Encoding.PEM))
            Output.write(Private.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()))
        os.replace(Temporary, Bundle)
    finally:
        Path(Temporary).unlink(missing_ok=True)
    return Bundle

def Browser_TLS(Window):
    Chain, Key = Window._Certificate, Window._Private_Key
    if bool(Chain) != bool(Key):
        raise ValueError("Supply both Certificate and Private_Key")
    if not Chain:
        if not (Window._Require_HTTPS or Window._HTTPS):
            return None
        try:
            Chain = _Identity(Window)
        except ImportError:
            if Window._Require_HTTPS:
                raise
            warnings.warn("cryptography unavailable. Serving HTTP.")
            return None
    Context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    Context.minimum_version = ssl.TLSVersion.TLSv1_2
    Context.load_cert_chain(Chain, Key or None)
    return Context

def _Response(Connection, Status, Content, Type="text/plain", Manual=False):
    Reply = Connection.respond(Status, "")
    Reply.body = Content if isinstance(Content, bytes) else Content.encode("utf-8")
    for Header in ("Content-Type", "Content-Length"):
        del Reply.headers[Header]
    Reply.headers["Content-Length"] = str(len(Reply.body))
    Reply.headers["Content-Type"] = Type if Type.startswith("image/") else Type + "; charset=utf-8"
    Reply.headers["X-Content-Type-Options"] = "nosniff"
    Reply.headers["Cache-Control"] = "no-store"
    Reply.headers["Referrer-Policy"] = "no-referrer"
    Sources = "default-src 'none'; img-src 'self'; style-src 'self'; script-src 'self'" if Manual else (
        "default-src 'self'; style-src 'unsafe-inline'; img-src 'self' blob: data:")
    Reply.headers["Content-Security-Policy"] = Sources + "; frame-ancestors 'none'; base-uri 'none'; form-action 'none'"
    return Reply

def _Require_Host(Window, Headers):
    Authority = Headers["Host"]
    Location = urlsplit("//" + Authority)
    if not Authority or any(Character in Authority for Character in "/@?#\\ \t\r\n"):
        raise ValueError("Invalid authority")
    if Location.port == 0 or Location.hostname not in {"127.0.0.1", "::1", "localhost", Window._IP,
                                                        *Window._Allowed_Hosts, *Window._Certificate_Hosts}:
        raise ValueError("Unknown host")
    return Authority

def Browser_Request(Server, Connection, Request):
    from .X_Runtime import HTML, JS
    Window = Server.gui
    Headers = Request.headers
    try:
        Host = _Require_Host(Window, Headers)
        Route = urlsplit(Request.path).path
        Origin = Headers.get("Origin")
        Cookies = SimpleCookie(Headers.get("Cookie", ""))
        Upgrade = Headers.get("Upgrade")
    except (ValueError, KeyError, CookieError):
        return _Response(Connection, 403, "Invalid request")
    if Route == "/_socket":
        Allowed = {Server.scheme + "://" + Host, *Window._Allowed_Origins}
        if Origin in Allowed and Server.cookie in Cookies:
            Session = Server.registry.resolve(Cookies[Server.cookie].value)
            if Session is not None:
                Connection.session = Session
                return None
        return _Response(Connection, 403, "Access denied")
    if Upgrade:
        return _Response(Connection, 400, "Invalid upgrade")
    if Route == "/_client.js":
        return _Response(Connection, 200, JS, "text/javascript")
    if Route.startswith("/_designer_help/"):
        Entry = getattr(Window, "_Manual_Files", {}).get(Route)
        if Entry and Entry[0].is_file() and Entry[0].resolve() == Entry[0]:
            return _Response(Connection, 200, Entry[0].read_bytes(), Entry[1], Manual=True)
    if Route != Window._Page_Route:
        return _Response(Connection, 404, "Not found")
    Icon = getattr(Window, "_Application_Icon", None)
    Body = HTML.replace('href="data:,"', f'href="data:image/png;base64,{Icon}"', 1) if Icon else HTML
    Response = _Response(Connection, 200, Body, "text/html")
    if Server.cookie in Cookies and Server.registry.resolve(Cookies[Server.cookie].value):
        return Response
    Credential = Server.registry.Issue(Window)
    if Credential is None:
        return _Response(Connection, 503, "Session limit")
    Flags = "; Path=/; HttpOnly; SameSite=Strict" + ("; Secure" if Server.secure else "")
    Response.headers["Set-Cookie"] = f"{Server.cookie}={Credential}{Flags}"
    return Response
