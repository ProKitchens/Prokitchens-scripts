# ProKitchens Scripts (ProKitchens/Prokitchens-scripts), REPO PUBLIC

## Reprise par Paul

**But** : pipelines de données Sales FR exécutés chaque nuit. Ils récupèrent les entreprises (INSEE Sirene, INPI, Google Places, BODACC, Alim'confiance), les appels d'offres (BOAMP...), ProFoods et les actualités, écrivent dans Supabase et envoient le digest lun/mer/ven.
**Où ça tourne** : GitHub Actions (onglet Actions du repo) + base Supabase, projet « Leads ». Résultats visibles dans l'app https://prokitchens-nine.vercel.app (page `/status`).
**Stack** : Python 3.12 (scripts à la racine et dans `scripts/`) ; certains workflows récupèrent aussi le repo **ProKitchens/Prokitchens** et lancent ses scripts `tsx` avec Node 20.

**Commandes** :
- `pip install -r requirements.txt` : dépendances Python (local)
- `gh workflow run <fichier>.yml` : lancer un workflow à la main ; `gh run list` / `gh run view <id> --log-failed` : diagnostiquer
- Digest : `gh workflow run weekly-digest.yml -f dry_run=false` (envoi réel), `dry_run=true` pour un simple test

**Dossiers importants** :
- `.github/workflows/` : les pipelines (`daily-*.yml` chaque nuit, `weekly-digest.yml` = digest lun/mer/ven, `weekly-cleanup.yml`)
- `scripts/` : scripts appelés par les workflows (`check_data_health.py` = section Santé du digest, `ingest_news.py`...)
- Racine : scripts historiques (`backfill_etablissements.py`, `daily_sirene_delta.py`, `inpi_*`, `google_enrich_*`) ; `prokitchens_env.py` lit les variables d'environnement
- `sql/` : requêtes utiles ; `notebooks/` : notebooks pédagogiques ; `passation-sales/` : **doc de reprise (commencer par le README)**

**Déployer** : `git push` sur `main`. Pas de Vercel ici : les workflows utilisent la nouvelle version au prochain run. Garder l'auteur git **ProKitchens**.

**Variables / secrets** : GitHub > Settings > Secrets and variables > Actions (et Vercel team pro-kitchens1 pour l'app). Jamais dans le code.

**Pièges connus** :
- **Repo public** : ne jamais committer de données clients, d'exports, de clés ni de fichiers `.env`. Vérifier `git status` avant chaque commit et ajouter les fichiers un par un (pas de `git add .`).
- GitHub **suspend les crons** d'un repo public après **60 jours sans commit** : faire au moins un commit par mois, ou réactiver les workflows dans l'onglet Actions.
- Base Supabase à **~448/500 Mo** (plan gratuit) : au-delà, les écritures échouent. Surveiller et purger.
- Les API publiques DILA (BOAMP, BODACC) renvoient parfois des 500 : un échec isolé se règle en relançant le workflow le lendemain.
- `backfill_etablissements.py` : la fonction Supabase `get_leads_with_etab_mismatch` dépasse parfois le timeout (code 57014).
- Erreur `next/font` dans un build Vercel : ponctuelle, relancer le déploiement.
