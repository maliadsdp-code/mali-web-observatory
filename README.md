# Mali Web Observatory

Outil de veille citoyenne pour surveiller la disponibilité et la performance des sites internet au Mali (gouvernementaux, publics, locaux, privés, télécoms, médias).

## 🚀 Fonctionnalités

- **Scanner** : Vérifie périodiquement les URLs avec User-Agent personnalisé (`MaliWebObservatory/1.0; Veille Citoyenne`)
- **SSL** : Détecte la validité des certificats SSL/TLS
- **Performance** : Mesure le temps de réponse (détection des sites lents > 2000ms)
- **Statut** : Classe les sites comme Opérationnels 🟢, Lents 🟠, SSL 🟡, Hors ligne 🔴
- **Dashboard** : Interface web sombre (Dark Mode) avec graphiques Chart.js
- **Scores** : Calcul de l'uptime (24h) et classement A/B/C par fiabilité
- **Comparatif** : Graphiques temps de réponse moyen et uptime par catégorie
- **Automatisation** : Workflow GitHub Actions (scan toutes les 30 minutes)

## 🗄️ Base de données (Supabase)

Le projet utilise **Supabase/PostgreSQL** pour le stockage des résultats.

Table : `monitors`

| Colonne | Type | Description |
|---------|------|-------------|
| id | uuid | Identifiant unique |
| url | text | URL du site |
| name | text | Nom lisible du site |
| category | text | Catégorie (Gouvernemental, Public, Local, Privé, Télécoms, Médias) |
| status | text | État (ok, slow, down, ssl_error) |
| response_time | numeric | Temps de réponse en ms |
| ssl_valid | boolean | Validité du certificat SSL |
| created_at | timestamptz | Horodatage du scan |

## 📦 Installation

```bash
# Cloner le repository
cd Mali\ Web\ Observatory

# Installer les dépendances
pip install -r requirements.txt
```

## 🔧 Configuration

### Variables d'environnement requises

```bash
export SUPABASE_URL="https://votre-projet.supabase.co"
export SUPABASE_KEY="votre-cle-anon-publique"
```

### Configuration Supabase

Créez la table `monitors` dans votre base Supabase :

```sql
create table monitors (
  id uuid primary key default uuid_generate_v4(),
  url text not null,
  name text,
  category text not null,
  status text not null,
  response_time numeric,
  ssl_valid boolean default false,
  created_at timestamptz default timezone('utc'::text, now()) not null
);
```

Ou utilisez l'interface web Supabase > Table Editor > Create new table.

## 🚦 Utilisation

### Lancer le scanner manuellement

```bash
python scanner.py
```

Le scanner lit la liste des sites intégrée, vérifie chaque URL et envoie les résultats à Supabase.

### Lancer le serveur web

```bash
python app.py
```

Le dashboard sera accessible sur : http://localhost:5000

**Sections de l'interface :**
- **Statistiques** : Résumé global (total, opérationnels, lents, hors ligne)
- **Onglets** : Filtrer par "Tous", "Gouvernement", "Privé/Télécoms"
- **Cartes Sites** : Badge catégorie + pastille d'état + uptime + temps de réponse
- **Classement** : Tableau trié par fiabilité (Score A/B/C)
- **Graphiques** : Uptime par catégorie & Temps de réponse moyen

## ⚙️ Automatisation (GitHub Actions)

Le workflow `.github/workflows/scan.yml` lance automatiquement un scan toutes les 30 minutes.

### Configuration des secrets GitHub

Dans Settings > Secrets and variables > Actions :
- `SUPABASE_URL` : URL de votre projet Supabase
- `SUPABASE_KEY` : Clé API anon publique

## 🛡️ Sécurité & Éthique

### Mentions légales (bas de page)

L'outil est conçu dans un cadre strictement indépendant, non-intrusif et respectueux du cadre légal du Mali :

- **Non-intrusif** : Les vérifications utilisent uniquement des requêtes HTTP standards (GET) sans tentative d'accès aux systèmes, sans injection de code, ni extraction de données personnelles.
- **Identifiable** : Le `User-Agent: MaliWebObservatory/1.0; Veille Citoyenne` permet aux administrateurs d'identifier et d'autoriser ces vérifications.
- **Respect RGPD/CNIL** : Aucune donnée personnelle n'est collectée ni stockée.
- **Neutralité réseau** : L'outil s'abstient de toute activité de scraping ou interaction avec les systèmes au-delà de requêtes de disponibilité basiques.
- **Transparence** : Les résultats sont fournis à titre indicatif uniquement.
- **Fréquence** : Scans périodiques non-intensifs (toutes les 30 minutes) pour éviter toute charge sur les infrastructures.

### Conformité légale

Conformément au cadre légal du Mali et aux normes internationales, cet outil respecte :
- Le droit à la neutralité du réseau
- Les principes de minimisation des données
- Les bonnes pratiques de cybersurveillance éthique
- Le respect des conditions d'utilisation des sites surveillés

## 🎯 Catégories de sites

- **Gouvernemental** : Présidence, Primature, ministères centraux
- **Public** : Éducation, santé, finances, institutions nationales
- **Local** : Mairies, services décentralisés
- **Privé** : Banques, assurances, entreprises
- **Télécoms** : Opérateurs mobiles et Internet
- **Médias** : Presse en ligne, portails d'information

## 📄 License

Outil citoyen open-source - Développé indépendamment.

---

**Développé avec ❤️ pour la veille citoyenne au Mali**