"""Contrôle quotidien : une source qui ne produit plus rien est une panne, même si son job est vert.

Vérifie la fraîcheur des données en base et l'état des workflows planifiés. Les problèmes sont
remontés dans le digest du lundi (--json FICHIER), pas par un email séparé.

Stdlib uniquement. Usage : python3 scripts/check_data_health.py [--json FICHIER]
Env : SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY, GITHUB_TOKEN, GITHUB_REPOSITORY.
"""
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

NOW = datetime.now(timezone.utc)

# (libellé, chemin REST, colonne date, âge max en jours). Seuils réglés sur le rythme observé
# sur 14 jours, plus une marge pour les retards de GitHub Actions (jusqu'à 12 h).
FRESHNESS_CHECKS = [
    ("Veille (articles)", "news_articles", "created_at", 2),
    ("Appels d'offres (avis)", "tender_notices", "ingested_at", 3),
    ("Appels d'offres (attributions)", "tenders", "ingested_at", 3),
    ("BODACC (procédures et ventes)", "signals?source=eq.bodacc", "ingested_at", 4),
    ("Alim'confiance", "signals?source=eq.alimconfiance", "ingested_at", 21),
    ("Nouveaux leads (Sirene)", "leads", "created_at", 3),
    ("ProFoods (demandes)", "profoods_demandes_clients", "created_at", 6),
    ("ProFoods (matchs)", "profoods_opportunites", "matched_at", 6),
]


def supabase_get(path, params, retry=True):
    base = os.environ["SUPABASE_URL"].rstrip("/")
    key = os.environ["SUPABASE_SERVICE_ROLE_KEY"]
    sep = "&" if "?" in path else "?"
    url = f"{base}/rest/v1/{path}{sep}{urllib.parse.urlencode(params)}"
    req = urllib.request.Request(url, headers={"apikey": key, "Authorization": f"Bearer {key}"})
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.load(resp)
    except urllib.error.HTTPError as exc:
        # Statement timeout à froid (57014) : la seconde lecture passe une fois le cache chaud.
        if retry and exc.code == 500 and b"57014" in exc.read():
            return supabase_get(path, params, retry=False)
        raise


def github_get(path):
    req = urllib.request.Request(
        f"https://api.github.com/repos/{os.environ['GITHUB_REPOSITORY']}/{path}",
        headers={"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}", "Accept": "application/vnd.github+json"},
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.load(resp)


def parse_ts(value):
    v = value.replace("Z", "+00:00")
    dt = datetime.fromisoformat(v if "T" in v else f"{v}T00:00:00")
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def age_days(dt):
    return (NOW - dt).total_seconds() / 86400


def check_freshness():
    problems = []
    for label, path, column, max_days in FRESHNESS_CHECKS:
        # Un enregistrement plus récent que le seuil suffit : trier toute la table (leads : 80 000 lignes,
        # sans index sur created_at) dépasse le délai Postgres et ressortait comme une fausse panne.
        cutoff = (NOW - timedelta(days=max_days)).isoformat()
        try:
            if path == "leads":
                # Pas d'index sur leads.created_at : le dernier id (clé primaire) donne le dernier créé.
                rows = supabase_get(path, {"select": column, "order": "id.desc", "limit": 1})
                if rows and parse_ts(rows[0][column]) >= parse_ts(cutoff):
                    continue
            else:
                if supabase_get(path, {"select": column, column: f"gte.{cutoff}", "limit": 1}):
                    continue
                rows = supabase_get(path, {"select": column, column: "not.is.null", "order": f"{column}.desc", "limit": 1})
        except Exception as exc:
            problems.append(f"{label} : lecture impossible ({exc})")
            continue
        if not rows:
            problems.append(f"{label} : aucune donnée en base")
            continue
        last = parse_ts(rows[0][column])
        problems.append(f"{label} : rien de nouveau depuis le {last:%d/%m/%Y} ({age_days(last):.0f} j, seuil {max_days} j)")
    return problems


def check_tender_sources():
    """Chaque source d'appels d'offres : dernier passage récent, en succès, et qui lit quelque chose."""
    since = (NOW - timedelta(days=7)).isoformat()
    rows = supabase_get(
        "tender_source_runs",
        {"select": "source,label,status,started_at,fetched,error", "started_at": f"gte.{since}", "order": "started_at.desc", "limit": 1000},
    )
    by_source = {}
    for r in rows:
        by_source.setdefault(r["source"], []).append(r)
    problems = []
    for source, runs in sorted(by_source.items()):
        last = runs[0]
        name = last.get("label") or source
        if age_days(parse_ts(last["started_at"])) > 3:
            problems.append(f"Source AO « {name} » : dernier passage le {parse_ts(last['started_at']):%d/%m}")
        elif last["status"] == "error":
            problems.append(f"Source AO « {name} » : en erreur ({(last.get('error') or '')[:120]})")
        elif len(runs) >= 3 and all((r.get("fetched") or 0) == 0 for r in runs[:3]):
            problems.append(f"Source AO « {name} » : 0 avis lu sur les 3 derniers passages")
    return problems


def check_workflows():
    """Workflows planifiés (Daily:/Weekly:) : désactivés, en échec, ou sans succès récent."""
    problems = []
    workflows = github_get("actions/workflows?per_page=100")["workflows"]
    for wf in workflows:
        name = wf["name"]
        if not name.startswith(("Daily:", "Weekly:")) or name == os.environ.get("GITHUB_WORKFLOW"):
            continue
        if wf["state"] in ("disabled_manually", "deleted"):
            continue
        if wf["state"] != "active":
            problems.append(f"Workflow « {name} » : désactivé ({wf['state']})")
            continue
        # Le filtre status=completed de l'API omet parfois le run le plus récent : on filtre nous-mêmes.
        runs = [r for r in github_get(f"actions/workflows/{wf['id']}/runs?per_page=10")["workflow_runs"] if r["status"] == "completed"]
        if not runs:
            problems.append(f"Workflow « {name} » : aucun run terminé")
            continue
        if runs[0]["conclusion"] != "success":
            problems.append(f"Workflow « {name} » : dernier run en {runs[0]['conclusion']} ({runs[0]['html_url']})")
            continue
        max_days = 8 if name.startswith("Weekly:") else 2
        last_ok = parse_ts(runs[0]["created_at"])
        if age_days(last_ok) > max_days:
            problems.append(f"Workflow « {name} » : pas de run réussi depuis le {last_ok:%d/%m}")
    return problems


def main():
    out = sys.argv[sys.argv.index("--json") + 1] if "--json" in sys.argv else None
    problems = check_freshness() + check_tender_sources() + check_workflows()
    print(f"{len(problems)} problème(s)" if problems else "Tout est à jour.")
    for p in problems:
        print(f"  - {p}")
    if out:
        with open(out, "w") as f:
            json.dump(problems, f, ensure_ascii=False)
    return 0


if __name__ == "__main__":
    sys.exit(main())
