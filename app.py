"""
Hontop — Minimal Honcho Dashboard
===================================
A lightweight read-only dashboard for self-hosted Honcho.
Queries the Honcho API server-side and renders a clean HTML page.
"""

import os
import json
import urllib.request
import urllib.error
from datetime import datetime
from pathlib import Path

import uvicorn
from fastapi import FastAPI, Query
from fastapi.responses import HTMLResponse

app = FastAPI(title="Hontop", version="1.0.0")

HONCHO_API = os.getenv("HONCHO_API_URL", "http://localhost:8000")
WORKSPACE = os.getenv("HONCHO_WORKSPACE", "hermes")


def honcho_api(method: str, path: str, data: dict | None = None):
    """Call the Honcho API with GET or POST."""
    url = f"{HONCHO_API}{path}"
    if method == "GET":
        req = urllib.request.Request(url)
    else:
        body = json.dumps(data).encode() if data else b"{}"
        req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=10) as resp:
        return json.loads(resp.read())


def honcho_get_raw(path: str):
    """GET request without body."""
    return honcho_api("GET", path)


def honcho_post(path: str, data: dict):
    """POST request with JSON body."""
    return honcho_api("POST", path, data)


def fmt_time(iso: str) -> str:
    if not iso:
        return "-"
    try:
        dt = datetime.fromisoformat(iso.replace("Z", "+00:00"))
        return dt.strftime("%Y-%m-%d %H:%M:%S")
    except (ValueError, TypeError):
        return iso[:19]


def time_ago(iso: str) -> str:
    if not iso:
        return "-"
    try:
        dt = datetime.fromisoformat(iso.replace("Z", "+00:00"))
        if dt.tzinfo:
            # make naive
            dt = dt.replace(tzinfo=None)
        delta = datetime.utcnow() - dt
    except (ValueError, TypeError):
        try:
            dt = datetime.strptime(iso[:19], "%Y-%m-%dT%H:%M:%S")
            delta = datetime.utcnow() - dt
        except:
            return iso[:19]

    days = delta.days
    hours, rem = divmod(delta.seconds, 3600)
    minutes = rem // 60

    if days > 0:
        return f"{days}d {hours}h ago"
    elif hours > 0:
        return f"{hours}h {minutes}m ago"
    else:
        return f"{minutes}m ago"


def color_for_tokens(t: int) -> str:
    if t < 500:
        return "#6b7280"
    elif t < 2000:
        return "#f59e0b"
    elif t < 10000:
        return "#f97316"
    return "#ef4444"


def color_for_msgs(n: int) -> str:
    if n < 5:
        return "#6b7280"
    elif n < 20:
        return "#f59e0b"
    elif n < 50:
        return "#3b82f6"
    return "#8b5cf6"


def bright_color(i: int) -> str:
    palette = [
        "#6366f1", "#8b5cf6", "#a855f7", "#d946ef",
        "#ec4899", "#f43f5e", "#f97316", "#eab308",
        "#22c55e", "#14b8a6", "#06b6d4", "#3b82f6",
    ]
    return palette[i % len(palette)]


DASHBOARD_HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Hontop — Honcho Dashboard</title>
<style>
  :root {
    --bg: #0f172a;
    --surface: #1e293b;
    --surface2: #334155;
    --text: #e2e8f0;
    --text2: #94a3b8;
    --text3: #64748b;
    --accent: #6366f1;
    --accent2: #a78bfa;
    --border: #334155;
    --green: #22c55e;
    --yellow: #f59e0b;
    --red: #ef4444;
    --radius: 8px;
  }
  * { margin: 0; padding: 0; box-sizing: border-box; }
  body {
    font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', system-ui, sans-serif;
    background: var(--bg);
    color: var(--text);
    line-height: 1.5;
    padding: 24px;
  }
  .header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 32px;
    padding-bottom: 16px;
    border-bottom: 1px solid var(--border);
  }
  .header h1 {
    font-size: 24px;
    font-weight: 700;
    background: linear-gradient(135deg, var(--accent), var(--accent2));
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
  }
  .header .sub {
    color: var(--text3);
    font-size: 13px;
  }
  .header .sub span { color: var(--text2); }
  .stats-row {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(160px, 1fr));
    gap: 12px;
    margin-bottom: 32px;
  }
  .stat-card {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: var(--radius);
    padding: 16px;
    text-align: center;
  }
  .stat-card .value {
    font-size: 28px;
    font-weight: 700;
    color: var(--accent2);
  }
  .stat-card .label {
    font-size: 12px;
    color: var(--text3);
    text-transform: uppercase;
    letter-spacing: 0.05em;
    margin-top: 4px;
  }
  .stat-card.peers .value { color: var(--green); }
  .stat-card.sessions .value { color: #3b82f6; }
  .stat-card.conclusions .value { color: #a855f7; }
  .stat-card.tokens .value { color: #f97316; }
  .stat-card.messages .value { color: #22d3ee; }

  .card {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: var(--radius);
    padding: 20px;
    margin-bottom: 24px;
  }
  .card h2 {
    font-size: 16px;
    font-weight: 600;
    margin-bottom: 16px;
    color: var(--text);
    display: flex;
    align-items: center;
    gap: 8px;
  }
  .card h2 .count {
    font-size: 12px;
    font-weight: 400;
    color: var(--text3);
    background: var(--surface2);
    padding: 2px 8px;
    border-radius: 999px;
  }
  table {
    width: 100%;
    border-collapse: collapse;
    font-size: 13px;
  }
  th {
    text-align: left;
    padding: 8px 12px;
    color: var(--text3);
    font-weight: 500;
    font-size: 11px;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    border-bottom: 1px solid var(--border);
  }
  td {
    padding: 10px 12px;
    border-bottom: 1px solid var(--border);
    vertical-align: top;
  }
  tr:last-child td { border-bottom: none; }
  tr:hover td { background: rgba(99, 102, 241, 0.04); }
  .peer-tag {
    display: inline-block;
    padding: 2px 8px;
    border-radius: 999px;
    font-size: 11px;
    font-weight: 500;
  }
  .msg-preview {
    color: var(--text2);
    font-size: 12px;
    max-width: 400px;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
  .time { color: var(--text3); font-size: 12px; white-space: nowrap; }
  .tokens-bar {
    display: inline-block;
    height: 6px;
    border-radius: 3px;
    min-width: 20px;
  }
  .empty {
    text-align: center;
    padding: 32px;
    color: var(--text3);
    font-size: 14px;
  }
  .badge {
    display: inline-block;
    padding: 1px 6px;
    border-radius: 4px;
    font-size: 11px;
    font-weight: 500;
  }
  .badge.user { background: rgba(99, 102, 241, 0.2); color: #818cf8; }
  .badge.ai { background: rgba(34, 197, 94, 0.2); color: #4ade80; }
  .badge.system { background: rgba(100, 116, 139, 0.2); color: #94a3b8; }
  .badge.tg { background: rgba(6, 182, 212, 0.2); color: #22d3ee; }
  .observation {
    padding: 6px 0;
    border-bottom: 1px solid rgba(51, 65, 85, 0.5);
    font-size: 13px;
  }
  .observation:last-child { border-bottom: none; }
  .observation .time { display: inline; font-size: 11px; margin-right: 8px; }
  .observation .text { color: var(--text2); }
  .summary-box {
    background: var(--surface2);
    border-radius: 6px;
    padding: 12px;
    margin: 4px 0;
    font-size: 12px;
    color: var(--text2);
    line-height: 1.6;
  }
  .conclusion-item {
    padding: 6px 0;
    border-bottom: 1px solid rgba(51, 65, 85, 0.4);
  }
  .conclusion-item:last-child { border-bottom: none; }
  .conclusion-peer { font-size: 11px; color: var(--text3); }
  .conclusion-text { color: var(--text2); font-size: 13px; }
  .refresh {
    font-size: 12px;
    color: var(--accent);
    text-decoration: none;
  }
  .refresh:hover { text-decoration: underline; }
  .pill {
    display: inline-block;
    padding: 2px 8px;
    border-radius: 999px;
    font-size: 11px;
    font-weight: 500;
    color: white;
  }
  .footer {
    text-align: center;
    padding: 24px 0 8px;
    font-size: 12px;
    color: var(--text3);
    border-top: 1px solid var(--border);
    margin-top: 32px;
  }
</style>
</head>
<body>

<div class="header">
  <div>
    <h1>◈ Hontop</h1>
    <div class="sub">Honcho Dashboard · workspace <span>{{workspace}}</span> · <a href="/" class="refresh">↻ refresh</a></div>
  </div>
  <div class="sub" style="text-align:right;">{{now}}<br><span>v3.0.9</span></div>
</div>

<!-- Stats -->
<div class="stats-row">
  <div class="stat-card peers">
    <div class="value">{{peers_total}}</div>
    <div class="label">Peers</div>
  </div>
  <div class="stat-card sessions">
    <div class="value">{{sessions_total}}</div>
    <div class="label">Sessions</div>
  </div>
  <div class="stat-card messages">
    <div class="value">{{messages_total}}</div>
    <div class="label">Messages</div>
  </div>
  <div class="stat-card tokens">
    <div class="value">{{tokens_total}}</div>
    <div class="label">Tokens Stored</div>
  </div>
  <div class="stat-card conclusions">
    <div class="value">{{conclusions_total}}</div>
    <div class="label">Conclusions</div>
  </div>
  <div class="stat-card">
    <div class="value">{{observations_total}}</div>
    <div class="label">Observations</div>
  </div>
</div>

<!-- Peers -->
<div class="card">
  <h2>👤 Peers <span class="count">{{peers_total}}</span></h2>
  <table>
    <tr><th>Peer ID</th><th>Created</th><th>Observations</th><th>Card</th></tr>
    {{peers_rows}}
  </table>
</div>

<!-- Sessions -->
<div class="card">
  <h2>💬 Sessions <span class="count">{{sessions_total}}</span></h2>
  <table>
    <tr><th>Session</th><th>Messages</th><th>Tokens</th><th>Users</th><th>Last Activity</th><th>Preview</th></tr>
    {{sessions_rows}}
  </table>
</div>

<!-- Conclusions / Observations -->
<div class="card">
  <h2>🧠 Recent Conclusions <span class="count">{{conclusions_total}}</span></h2>
  {{conclusions_list}}
</div>

<div class="card">
  <h2>🔍 Peers with Observations</h2>
  {{observations_sections}}
</div>

<div class="footer">
  Hontop · queries Honcho API at {{honcho_api}} · auto-refresh to see latest
</div>

</body>
</html>"""


def render_dashboard():
    """Gather all data and render the HTML template."""
    # Peers
    peers_resp = honcho_post("/v3/workspaces/" + WORKSPACE + "/peers/list", {})
    peers = peers_resp.get("items", [])

    # Sessions
    sessions_resp = honcho_post("/v3/workspaces/" + WORKSPACE + "/sessions/list", {"size": 50})
    sessions = sessions_resp.get("items", [])

    # Conclusions
    conclusions_resp = honcho_post("/v3/workspaces/" + WORKSPACE + "/conclusions/list", {"size": 100})
    conclusions = conclusions_resp.get("items", [])

    # Enrich sessions with messages
    enriched_sessions = []
    total_messages = 0
    total_tokens = 0
    total_observations = 0

    peer_data = {}
    for p in peers:
        pid = p["id"]
        ctx = honcho_get_raw(f"/v3/workspaces/{WORKSPACE}/peers/{pid}/context")
        card = honcho_get_raw(f"/v3/workspaces/{WORKSPACE}/peers/{pid}/card")
        rep = ctx.get("representation", "")
        obs_count = sum(1 for line in rep.split("\n") if line.strip().startswith("["))
        total_observations += obs_count
        peer_data[pid] = {"ctx": rep, "card": card.get("peer_card"), "obs_count": obs_count}

    for s in sessions:
        sid = s["id"]
        msgs_resp = honcho_post(
            f"/v3/workspaces/{WORKSPACE}/sessions/{sid}/messages/list",
            {"size": 200},
        )
        msgs = msgs_resp.get("items", [])
        n_msgs = msgs_resp.get("total", len(msgs))
        total_messages += n_msgs

        t_tokens = sum(m.get("token_count", 0) or 0 for m in msgs)
        total_tokens += t_tokens

        users = list(set(m.get("peer_id", "") for m in msgs if m.get("peer_id", "") != "hermes"))

        last = msgs[-1] if msgs else None
        preview = (last.get("content", "")[:150].replace("\n", " ")) if last else ""

        enriched_sessions.append({
            "id": sid,
            "created": s.get("created_at", ""),
            "msgs": n_msgs,
            "tokens": t_tokens,
            "users": users,
            "last_time": last.get("created_at", "") if last else s.get("created_at", ""),
            "preview": preview,
        })

    # Sort sessions by last activity (newest first)
    enriched_sessions.sort(key=lambda s: s["last_time"], reverse=True)

    # Filter meaningful conclusions
    meaningful_conclusions = [
        c for c in conclusions
        if c.get("conclusion", c.get("content", ""))
    ]

    # Build HTML
    now_str = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S UTC")

    # Peers rows
    peers_rows = ""
    for i, p in enumerate(peers):
        pid = p["id"]
        pd = peer_data.get(pid, {})
        obs_n = pd.get("obs_count", 0)
        has_card = "yes" if pd.get("card") else ""
        color = bright_color(i)
        peers_rows += (
            f"<tr><td><span class='peer-tag' style='background:{color}22;color:{color}'>{pid}</span></td>"
            f"<td class='time'>{fmt_time(p.get('created_at',''))}</td>"
            f"<td>{obs_n}</td>"
            f"<td style='color:var(--text3);'>{'📋' if has_card else '—'}</td></tr>"
        )

    # Sessions rows
    sessions_rows = ""
    for s in enriched_sessions:
        tok_color = color_for_tokens(s["tokens"])
        msg_color = color_for_msgs(s["msgs"])
        users_str = ", ".join(
            f"<span class='badge user'>{u.split('-')[-1][:12]}</span>" if u else "—"
            for u in s["users"]
        ) if s["users"] else "<span class='text3'>—</span>"

        sessions_rows += (
            f"<tr>"
            f"<td style='font-weight:500;'>{s['id'][:40]}</td>"
            f"<td><span style='color:{msg_color};font-weight:600;'>{s['msgs']}</span></td>"
            f"<td><span style='color:{tok_color};font-weight:600;'>{s['tokens']}</span>"
            f" <span class='tokens-bar' style='width:{min(200, max(20, s['tokens']//100))}px;background:{tok_color}'></span></td>"
            f"<td>{users_str}</td>"
            f"<td class='time'>{fmt_time(s['last_time'])}<br><span style='font-size:11px;color:var(--text3)'>({time_ago(s['last_time'])})</span></td>"
            f"<td><div class='msg-preview'>{s['preview'][:100]}</div></td>"
            f"</tr>"
        )

    if not enriched_sessions:
        sessions_rows = (
            "<tr><td colspan='6' class='empty'>No sessions yet — data accumulates as you chat.</td></tr>"
        )

    # Conclusions list
    if meaningful_conclusions:
        conclusions_list = ""
        for c in meaningful_conclusions[:20]:
            txt = c.get("conclusion", c.get("content", ""))[:200]
            pid = c.get("peer_id", c.get("about", "?"))
            conclusions_list += (
                f"<div class='conclusion-item'>"
                f"<span class='conclusion-peer'>[{fmt_time(c.get('created_at',''))}] about <strong>{pid}</strong></span>"
                f"<div class='conclusion-text'>{txt}</div>"
                f"</div>"
            )
    else:
        conclusions_list = (
            "<div class='empty'>No conclusions yet — Honcho builds these over time as it reasons about conversations.</div>"
        )

    # Observations sections
    obs_sections = ""
    for pid, pd in sorted(peer_data.items(), key=lambda x: -x[1]["obs_count"]):
        ctx = pd["ctx"]
        obs = []
        in_list = False
        for line in ctx.split("\n"):
            if line.strip().startswith("["):
                obs.append(line.strip())
                in_list = True
            elif in_list and line.strip():
                obs[-1] += " " + line.strip().replace("\n", " ")
            elif in_list and not line.strip():
                in_list = False

        if not obs:
            continue

        obs_html = ""
        for o in obs[:15]:
            ts_end = o.index("]") if "]" in o else 19
            ts = o[1:ts_end]
            text = o[ts_end+1:].strip()
            obs_html += f"<div class='observation'><span class='time'>{ts}</span><span class='text'>{text}</span></div>"

        if len(obs) > 15:
            obs_html += f"<div style='text-align:center;color:var(--text3);font-size:12px;padding:4px;'>+ {len(obs)-15} more</div>"

        color = bright_color(sum(ord(c) for c in pid) % 12)
        obs_sections += (
            f"<div style='margin-bottom:16px;'>"
            f"<div style='display:flex;align-items:center;gap:8px;margin-bottom:8px;'>"
            f"<span class='peer-tag' style='background:{color}22;color:{color}'>{pid}</span>"
            f"<span style='color:var(--text3);font-size:12px;'>({len(obs)} observations)</span></div>"
            f"{obs_html}</div>"
        )

    if not obs_sections:
        obs_sections = "<div class='empty'>No observations yet. They accumulate as Honcho processes conversations.</div>"

    dashboard = (
        DASHBOARD_HTML
        .replace("{{workspace}}", WORKSPACE)
        .replace("{{now}}", now_str)
        .replace("{{honcho_api}}", HONCHO_API)
        .replace("{{peers_total}}", str(len(peers)))
        .replace("{{sessions_total}}", str(len(sessions)))
        .replace("{{messages_total}}", str(total_messages))
        .replace("{{tokens_total}}", str(total_tokens))
        .replace("{{conclusions_total}}", str(len(meaningful_conclusions)))
        .replace("{{observations_total}}", str(total_observations))
        .replace("{{peers_rows}}", peers_rows)
        .replace("{{sessions_rows}}", sessions_rows)
        .replace("{{conclusions_list}}", conclusions_list)
        .replace("{{observations_sections}}", obs_sections)
    )
    return dashboard


@app.get("/", response_class=HTMLResponse)
def index():
    try:
        return render_dashboard()
    except Exception as e:
        return HTMLResponse(
            f"<html><body style='background:#0f172a;color:#e2e8f0;padding:40px;font-family:sans-serif;'>"
            f"<h2>⚠️ Hontop could not reach Honcho</h2>"
            f"<p>Error: {e}</p>"
            f"<p>Make sure Honcho is running at <code>{HONCHO_API}</code></p>"
            f"</body></html>",
            status_code=503,
        )


if __name__ == "__main__":
    port = int(os.getenv("HONTOP_PORT", "8080"))
    print(f"◈ Hontop starting on http://0.0.0.0:{port}")
    print(f"  → Honcho API: {HONCHO_API}")
    print(f"  → Workspace:  {WORKSPACE}")
    uvicorn.run(app, host="0.0.0.0", port=port, log_level="info")
