"""Vercel entry point for the same endpoints served by the local server."""
from flask import Flask, jsonify, request

from tools.dev_server import ROOT, ROUTES, accounts, body_limit, catalogue, dispatch, eventdata
from tools.vercel_store import restore_auth, save_auth, snapshot

app = Flask(__name__)
CATALOGUE = catalogue.load(ROOT)
READ_ONLY_ROUTES = {
    "/api/auth/me", "/api/events/public",
    "/api/me/applications", "/api/me/events", "/api/me/registrations",
    "/api/host/registrations",
    "/api/admin/applications", "/api/admin/events", "/api/admin/registrations",
    "/api/admin/users", "/api/admin/audit",
}


class RequestMailer(accounts.Mailer):
    def send_otp_async(self, to, name, otp):
        # Finish sending before Vercel can suspend the invocation.
        self._send(to, name, otp)


@app.after_request
def prevent_caching(response):
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response


@app.route("/api", methods=["POST"])
@app.route("/api/<path:route>", methods=["POST"])
def handle_api(route=None):
    path = "/api/" + (route or request.args.get("route", ""))
    if path not in ROUTES:
        return jsonify(error="Not found"), 404
    if request.mimetype != "application/json":
        return jsonify(ok=False, error="Unsupported Media Type: application/json required"), 415
    request.max_content_length = body_limit(path)
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return jsonify(ok=False, error="Bad request"), 400
    read_only = path in READ_ONLY_ROUTES
    try:
        with snapshot(read_only=read_only) as (data_dir, state):
            config = accounts.load_config(ROOT)
            config["legacy_import"] = False
            service = accounts.Accounts(config, accounts.Store(data_dir), RequestMailer(config))
            if not read_only:
                restore_auth(service, state)
            data = eventdata.EventData(service, CATALOGUE, data_dir)
            client = request.headers.get("x-vercel-forwarded-for", request.remote_addr or "")
            status, payload = dispatch(path, body, client, service, data)
            if not read_only:
                save_auth(service, state)
        return jsonify(payload), status
    except Exception as exc:
        app.logger.error("EvAtlas API failed (%s)", type(exc).__name__)
        return jsonify(ok=False, error="server-unavailable"), 503
