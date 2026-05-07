import os
import time
import ssl
import socket
import json
import uuid
from datetime import datetime, timezone
from urllib.parse import urlparse
from typing import Dict, Any, List

import requests
from supabase import create_client, Client

USER_AGENT = "MaliWebObservatory/1.0; Veille Citoyenne"

# Configuration des sites avec catégories
SITES: List[Dict[str, str]] = [
    {"url": "https://www.gouv.ml", "name": "Gouvernement du Mali", "category": "Gouvernemental"},
    {"url": "https://www.presidence.gouv.ml", "name": "Présidence du Mali", "category": "Gouvernemental"},
    {"url": "https://www.primature.gov.ml", "name": "Primature", "category": "Gouvernemental"},
    {"url": "https://www.ministere-finances.ml", "name": "Ministère des Finances", "category": "Public"},
    {"url": "https://www.ministere-education.gov.ml", "name": "Ministère de l'Éducation", "category": "Public"},
    {"url": "https://www.ministere-sante.ml", "name": "Ministère de la Santé", "category": "Public"},
    {"url": "https://www.assembleenationale.ml", "name": "Assemblée Nationale", "category": "Public"},
    {"url": "https://www.mairie-bamako.ml", "name": "Mairie de Bamako", "category": "Local"},
    {"url": "https://www.dnaco.ml", "name": "Aéroport de Bamako", "category": "Local"},
    {"url": "https://www.orange.ml", "name": "Orange Mali", "category": "Télécoms"},
    {"url": "https://www.malitel.ml", "name": "Malitel", "category": "Télécoms"},
    {"url": "https://www.planor.ml", "name": "Planor Mali", "category": "Télécoms"},
    {"url": "https://www.maliweb.net", "name": "MaliWeb", "category": "Médias"},
    {"url": "https://www.journalduMali.com", "name": "Journal du Mali", "category": "Médias"},
    {"url": "https://www.bamada.net", "name": "Bamada.net", "category": "Médias"},
    {"url": "https://www.ecobank.ml", "name": "Ecobank Mali", "category": "Privé"},
    {"url": "https://www.bankofafrica.ml", "name": "Bank of Africa", "category": "Privé"},
    {"url": "https://www.totalenergies.ml", "name": "TotalEnergies Mali", "category": "Privé"},
]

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

def check_ssl(url: str) -> bool:
    """Vérifie la validité du certificat SSL d'une URL."""
    try:
        parsed = urlparse(url)
        hostname = parsed.hostname
        port = parsed.port or 443
        
        context = ssl.create_default_context()
        with socket.create_connection((hostname, port), timeout=10) as sock:
            with context.wrap_socket(sock, server_hostname=hostname) as ssock:
                cert = ssock.getpeercert()
                return cert is not None
    except Exception:
        return False

def scan_url(site: Dict[str, str]) -> Dict[str, Any]:
    """
    Scan une URL et retourne les métriques.
    
    Statuts détectés :
    - Down : status_code != 200
    - Lent : response_time > 2000ms
    """
    url = site["url"]
    
    ssl_valid = check_ssl(url)
    
    status_code: int | None = None
    response_time_ms: float | None = None
    
    try:
        start_time = time.perf_counter()
        response = requests.get(
            url,
            headers={"User-Agent": USER_AGENT},
            timeout=10,
            verify=True,
            allow_redirects=True,
        )
        elapsed = (time.perf_counter() - start_time) * 1000
        
        status_code = response.status_code
        response_time_ms = round(elapsed, 2)
    except requests.exceptions.RequestException:
        status_code = 0
        response_time_ms = None
    
    # Détermination du statut
    if status_code != 200:
        status = "down"
    elif response_time_ms and response_time_ms > 2000:
        status = "slow"
    elif not ssl_valid:
        status = "ssl_error"
    else:
        status = "ok"
    
    return {
        "id": str(uuid.uuid4()),
        "url": url,
        "name": site["name"],
        "category": site["category"],
        "status": status,
        "response_time": response_time_ms,
        "ssl_valid": ssl_valid,
        "status_code": status_code,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }

def save_to_supabase(client: Client, result: Dict[str, Any]) -> None:
    """Sauvegarde un resultat de scan dans Supabase."""
    try:
        data = {
            "id": result["id"],
            "url": result["url"],
            "name": result["name"],
            "category": result["category"],
            "status": result["status"],
            "response_time": result["response_time"],
            "ssl_valid": result["ssl_valid"],
            "created_at": result["created_at"],
        }
        
        client.table("monitors").insert(data).execute()
        print(f"  OK {result['url']} sauvegardé dans Supabase")
    except Exception as e:
        print(f"  ERREUR Supabase pour {result['url']}: {e}")

def main() -> None:
    """Point d'entrée principal du scanner."""
    print(f"\n{'='*60}")
    print(f"  Mali Web Observatory - Scanner")
    print(f"  Démarré : {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"{'='*60}\n")
    
    try:
        client = get_supabase_client()
    except ValueError as e:
        print(f"Erreur de configuration : {e}")
        print("\nVeuillez définir SUPABASE_URL et SUPABASE_KEY")
        print("dans vos variables d'environnement.\n")
        return
    
    results: List[Dict[str, Any]] = []
    
    for site in SITES:
        print(f"Scan de {site['url']}...")
        result = scan_url(site)
        results.append(result)
        
        # Affichage console formaté
        status_display = {
            "ok": "[OK]",
            "slow": "[LENT]",
            "down": "[DOWN]",
            "ssl_error": "[SSL]",
        }[result["status"]]
        
        rt = result["response_time"]
        rt_str = f"{rt:.0f}ms" if rt else "N/A"
        
        print(f"    Statut  : {status_display}")
        print(f"    SSL     : {'OK' if result['ssl_valid'] else 'NOK'}")
        print(f"    Temps   : {rt_str}")
        print()
        
        save_to_supabase(client, result)
    
    # Résumé
    total = len(results)
    ok = sum(1 for r in results if r["status"] == "ok")
    slow = sum(1 for r in results if r["status"] == "slow")
    down = sum(1 for r in results if r["status"] == "down")
    ssl_err = sum(1 for r in results if r["status"] == "ssl_error")
    
    print(f"{'='*60}")
    print(f"  Résumé du scan")
    print(f"{'='*60}")
    print(f"  Total   : {total}")
    print(f"  OK      : {ok}")
    print(f"  LENT    : {slow}")
    print(f"  SSL     : {ssl_err}")
    print(f"  DOWN    : {down}")
    print(f"{'='*60}\n")

if __name__ == "__main__":
    main()