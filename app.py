import os
import uuid
from datetime import datetime, timezone, timedelta
from typing import Dict, Any, List

from flask import Flask, render_template, jsonify
from supabase import create_client, Client

app = Flask(__name__)

# Configuration des catégories avec ordre pour les onglets
CATEGORIES = {
    "Tous": ["Gouvernemental", "Public", "Local", "Privé", "Télécoms", "Médias"],
    "Gouvernement": ["Gouvernemental", "Public", "Local"],
    "Privé/Télécoms": ["Privé", "Télécoms", "Médias"],
}

def get_supabase_client() -> Client:
    """Crée et retourne un client Supabase."""
    supabase_url = os.getenv("SUPABASE_URL")
    supabase_key = os.getenv("SUPABASE_KEY")
    
    if not supabase_url or not supabase_key:
        raise ValueError(
            "Les variables d'environnement SUPABASE_URL et SUPABASE_KEY "
            "doivent être définies."
        )
    
    return create_client(supabase_url, supabase_key)

def get_recent_scans(client: Client, hours: int = 24) -> List[Dict[str, Any]]:
    """Récupère les scans récents depuis Supabase."""
    cutoff = (datetime.now(timezone.utc) - timedelta(hours=hours)).isoformat()
    
    try:
        response = client.table("monitors") \
            .select("*") \
            .gte("created_at", cutoff) \
            .order("created_at", desc=True) \
            .execute()
        return response.data
    except Exception as e:
        print(f"Erreur lors de la récupération des scans : {e}")
        return []

def calculate_uptime(scans: List[Dict[str, Any]], url: str) -> float:
    """Calcule le taux d'uptime (24h) pour une URL."""
    url_scans = [s for s in scans if s["url"] == url]
    if not url_scans:
        return 0.0
    
    successful = sum(
        1 for s in url_scans
        if s.get("status_code") and s["status_code"] < 400
    )
    return (successful / len(url_scans)) * 100

def get_last_scan(scans: List[Dict[str, Any]], url: str) -> Dict[str, Any] | None:
    """Retourne le dernier scan pour une URL donnée."""
    url_scans = [s for s in scans if s["url"] == url]
    return url_scans[0] if url_scans else None

def determine_status(scan: Dict[str, Any]) -> str:
    """Détermine le statut d'un scan."""
    status_code = scan.get("status_code")
    response_time = scan.get("response_time")
    ssl_valid = scan.get("ssl_valid", False)
    
    if not status_code or status_code >= 400:
        return "down"
    elif response_time and response_time > 2000:
        return "slow"
    elif not ssl_valid:
        return "ssl_error"
    else:
        return "ok"

def assign_rank(rank_index: int, total: int) -> str:
    """Assigne une note A/B/C selon le rang."""
    if total == 0:
        return "C"
    if rank_index < total * 0.33:
        return "A"
    elif rank_index < total * 0.66:
        return "B"
    else:
        return "C"

def get_avg_response_by_category(scans: List[Dict[str, Any]], category: str) -> float:
    """Calcule le temps de réponse moyen pour une catégorie."""
    cat_scans = [
        s for s in scans
        if s.get("category") == category and s.get("response_time") is not None
    ]
    if not cat_scans:
        return 0.0
    
    return sum(s["response_time"] for s in cat_scans) / len(cat_scans)

@app.route("/")
def index():
    """Page principale du dashboard."""
    try:
        client = get_supabase_client()
    except ValueError as e:
        return str(e), 500
    
    # Récupération des données
    scans = get_recent_scans(client, hours=24)
    
    # Liste unique des sites (basée sur les derniers résultats)
    urls_seen = set()
    unique_sites: List[Dict[str, Any]] = []
    
    for scan in scans:
        url = scan["url"]
        if url not in urls_seen:
            urls_seen.add(url)
            unique_sites.append({
                "url": url,
                "name": scan.get("name", url),
                "category": scan.get("category", "Inconnu"),
            })
    
    # Si aucun scan n'existe, on utilise la liste intégrée
    if not unique_sites:
        from scanner import SITES
        unique_sites = [
            {"url": s["url"], "name": s["name"], "category": s["category"]}
            for s in SITES
        ]
    
    # Construction des données des sites
    sites_data: List[Dict[str, Any]] = []
    uptime_scores: Dict[str, float] = {}
    
    for site in unique_sites:
        url = site["url"]
        uptime = calculate_uptime(scans, url)
        uptime_scores[url] = uptime
        
        last_scan = get_last_scan(scans, url)
        status = determine_status(last_scan) if last_scan else "unknown"
        
        sites_data.append({
            "url": url,
            "name": site["name"],
            "category": site["category"],
            "uptime": round(uptime, 1),
            "status": status,
            "last_response_time": last_scan.get("response_time") if last_scan else None,
            "ssl_valid": last_scan.get("ssl_valid", False) if last_scan else False,
        })
    
    # Classement par uptime
    ranked = sorted(sites_data, key=lambda x: x["uptime"], reverse=True)
    for i, site in enumerate(ranked):
        site["rank"] = assign_rank(i, len(ranked))
    
    # Données pour le graphique
    categories_order = ["Gouvernemental", "Public", "Local", "Privé", "Télécoms", "Médias"]
    chart_data = {
        "labels": [],
        "uptime": [],
        "response_times": [],
    }
    
    for cat in categories_order:
        cat_sites = [s for s in sites_data if s["category"] == cat]
        if cat_sites:
            avg_uptime = sum(s["uptime"] for s in cat_sites) / len(cat_sites)
            avg_rt = get_avg_response_by_category(scans, cat)
            chart_data["labels"].append(cat)
            chart_data["uptime"].append(round(avg_uptime, 1))
            chart_data["response_times"].append(round(avg_rt, 0) if avg_rt > 0 else 0)
    
    return render_template(
        "index.html",
        sites=sites_data,
        chart_data=chart_data,
        categories=CATEGORIES,
    )

@app.route("/api/scans")
def api_scans():
    """Endpoint API pour les données de scans."""
    try:
        client = get_supabase_client()
    except ValueError as e:
        return jsonify({"error": str(e)}), 500
    
    scans = get_recent_scans(client, hours=24)
    return jsonify(scans)

@app.route("/api/summary")
def api_summary():
    """Endpoint API pour le résumé global."""
    try:
        client = get_supabase_client()
    except ValueError as e:
        return jsonify({"error": str(e)}), 500
    
    scans = get_recent_scans(client, hours=24)
    
    total = len(set(s["url"] for s in scans))
    if total == 0:
        return jsonify({"total": 0, "ok": 0, "slow": 0, "down": 0, "ssl_error": 0})
    
    ok = sum(1 for s in scans if s.get("status") == "ok")
    slow = sum(1 for s in scans if s.get("status") == "slow")
    down = sum(1 for s in scans if s.get("status") == "down")
    ssl_error = sum(1 for s in scans if s.get("status") == "ssl_error")
    
    return jsonify({
        "total": total,
        "ok": ok,
        "slow": slow,
        "down": down,
        "ssl_error": ssl_error,
        "percent_ok": round(ok / max(len(scans), 1) * 100, 1),
    })

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
