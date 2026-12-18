# Passation des outils Sales Ops ProKitchens - COMMENCER ICI

Repris par : le manager Sales FR, avec le compte **sales.fr@prokitchens.com**. Auteur : Maxime Debaugnies (stage termine le 19/12/2026).

## Les outils

| Repo GitHub (compte ProKitchens) | Ce que c'est | Ou ca tourne |
|---|---|---|
| Prokitchens | App Sales Hub (Next.js) : briefing SDR, scoring, appels d'offres, page /status | Vercel team pro-kitchens1, projet prokitchens |
| Prokitchens-scripts | Pipelines Python (Sirene, INPI, Google Places, BODACC, ProFoods, appels d'offres, digest) | GitHub Actions, chaque nuit |
| prokitchens-short-term | App short-term | Vercel pro-kitchens1 |
| prokitchens-timeline | App retroplanning dark kitchens | Vercel pro-kitchens1 |

Base de donnees : Supabase (PostgreSQL). Emails : Resend.

## Reprendre en 15 minutes (lundi)

1. Changer le mot de passe de sales.fr@prokitchens.com, activer la 2FA (Google, GitHub, Vercel, Supabase).
2. Dans le navigateur, se connecter au compte sales sur github.com et vercel.com.
3. Ouvrir **votre** Jupyter > Terminal, puis :
   ```bash
   curl -fsSL https://raw.githubusercontent.com/ProKitchens/Prokitchens-scripts/main/passation-sales/setup_manager.sh -o setup_manager.sh
   bash setup_manager.sh
   ```
   (si le repo est passe en prive : telecharger le fichier depuis GitHub et le deposer dans Jupyter)
4. Verifier : `gh auth status` et `vercel whoami` affichent le compte sales ; la page /status de l'app est verte.

## Faire evoluer un outil

```bash
cd ~/prokitchens/<projet> && claude
```
Decrire la modification en francais. Ensuite `git push` : Vercel redeploie seul, les pipelines utilisent la nouvelle version la nuit suivante.

## Surveillance

- Chaque matin : email digest + alerte en cas d'echec de pipeline.
- Chaque semaine : onglet Actions de Prokitchens-scripts (tout doit etre vert) et page /status.
- Une cle API expiree est la cause la plus frequente d'echec : la renouveler dans Vercel (Settings > Environment Variables) et dans GitHub (Settings > Secrets > Actions), puis "Re-run".

## Newsletter / digest

- Envoi lun/mer/ven vers 9h (Paris) via Resend, declenche par le cron Vercel `/api/cron/digest-trigger` (projet `prokitchens`) ; secours GitHub `Daily: Digest` (weekly-digest.yml).
- Cle : secret `RESEND_API_KEY` sur ProKitchens/Prokitchens-scripts (GitHub) et dans Vercel (team pro-kitchens1, projets prokitchens et prokitchens-short-term). Compte Resend : sales.fr@prokitchens.com.
- Destinataire : sales.fr@prokitchens.com, ecrit dans `.github/workflows/weekly-digest.yml` (NOTIFICATION_EMAIL_TO) et dans la variable Vercel NOTIFICATION_EMAIL_TO. Pour le changer, modifier ces deux endroits.
- Expediteur onboarding@resend.dev : tant que prokitchens.com n'est pas verifie dans Resend, seule l'adresse du compte recoit. Pour envoyer a d'autres adresses, demander a l'IT de verifier prokitchens.com dans Resend (enregistrements DNS fournis), puis definir NOTIFICATION_EMAIL_FROM sur une adresse de ce domaine (Vercel).
- Cle expiree ou revoquee : en creer une dans Resend, la mettre a jour aux deux endroits ci-dessus, puis lancer "Run workflow" sur Daily: Digest (dry_run = false).

## A faire par Paul

- **Cle SSH `PROKITCHENS_APP_SSH_KEY`** (secret de Prokitchens-scripts, sert au checkout de l'app dans les workflows) : verifier dans github.com/ProKitchens/Prokitchens > Settings > Deploy keys qu'une deploy key existe. Si aucune : `ssh-keygen -t ed25519 -f deploy_key -N ""`, ajouter `deploy_key.pub` en Deploy key (lecture seule), mettre le contenu de `deploy_key` dans le secret `PROKITCHENS_APP_SSH_KEY`, puis relancer Daily: Digest.
- **Token `GITHUB_DISPATCH_TOKEN`** (Vercel, projet prokitchens, production) : doit etre un fine-grained token du compte ProKitchens (repo Prokitchens-scripts, Actions: read and write). S'il est encore celui de Maxime, le declenchement de 9h s'arrete a son depart ; le cron de secours GitHub (9h41 UTC lun/mer/ven) envoie quand meme le digest, souvent avec du retard.
- **Apps Script des alertes ProFoods** (Google Sheets) : la copie deployee envoie encore a l'adresse Gmail de Maxime. Ouvrir Extensions > Apps Script dans le Sheet et remplacer `ALERT_EMAIL` par sales.fr@prokitchens.com (comme dans `scripts/profoods_sheets_sync_appscript.js`).

## Pannes connues au 18/12

Les 5 pannes de la section Sante du digest du 18/12 au matin. Quatre venaient d'un incident des API publiques DILA (BOAMP / BODACC) dans la nuit du 17 au 18/12. **Etat le 18/12 a 16h45 : tout est corrige ou contourne.** Tous les workflows Daily actifs sont verts, et le controle de sante du digest affiche « Tout est a jour » (0 panne).

| Source / flux | Cause | Statut au 18/12 |
|---|---|---|
| Source AO « BOAMP » | HTTP 500 de l'API BOAMP pendant le run de 3h44 UTC (incident DILA) | **Corrige** : 3 nouveaux essais (5 s / 15 s / 45 s) sur 429/5xx et timeouts, sous GitHub Actions seulement (`src/lib/tender-sources/boamp.ts`, repo Prokitchens). Relance verte |
| Source AO « BOAMP attributions » | Meme incident | **Corrige** (meme correctif). Relance verte |
| Workflow « Daily: Appels d'offres », etape « Sante des titulaires » | API BODACC en 429/5xx persistant sur 190 titulaires | **Corrige** : attentes 5 s / 15 s / 45 s et nouveaux essais sur timeout (`src/lib/titulaire-health.ts`). Relance verte, mais ce jour-la il n'y avait aucun titulaire a verifier : le nouveau chemin sera reellement exerce au run de la nuit |
| Workflow « Daily: Signaux metier » | Erreur 500 de l'API BODACC (`src/lib/api/bodacc.ts`) | **Corrige** : 3 nouveaux essais 5 s / 15 s / 45 s, sous GitHub Actions seulement. Relance verte |
| Workflow « Daily: Backfill + Fix Names » | La fonction Supabase `get_leads_with_etab_mismatch` prend ~8,5 s, juste a la limite du timeout de l'API (~8 s), quelle que soit la taille du lot. 3 echecs sur 30 jours | **Contourne** : 3 nouveaux essais 5 s / 15 s / 45 s sur le timeout 57014 (`backfill_etablissements.py`). Relance verte (1er essai en timeout, 2e reussi) |

**Reste a faire (non urgent)** : la fonction `get_leads_with_etab_mismatch` reste lente. Sa definition n'est dans aucun repo et la base n'a pas ete modifiee. Correction durable : lire la definition dans Supabase (SQL Editor), puis ajouter l'index manquant (`CREATE INDEX CONCURRENTLY`) seulement s'il reste de la place (base a ~448/500 Mo). Un `ALTER FUNCTION ... SET statement_timeout` serait sans effet : le timeout est arme au debut de l'appel. Les workflows « Google Places Enrich » et « Google Trends Momentum » sont desactives manuellement depuis fin novembre (choix volontaire, pas une panne).

## Phrases pour Claude Code

A copier dans le terminal apres avoir lance `claude` :

1. Ouvrir un projet : « Travaille dans ~/prokitchens/Prokitchens, fais un git pull, puis [ta demande], et termine par commit et push. »
2. Diagnostiquer un workflow en echec : « Travaille dans ~/prokitchens/Prokitchens-scripts, fais un git pull. Le workflow "Daily: Appels d'offres" est en echec : lis les derniers runs avec gh run list et gh run view --log-failed, explique-moi la cause en francais et propose une correction. Ne modifie rien avant mon accord et n'affiche aucune cle. »
3. Changer le destinataire du digest : « Travaille dans ~/prokitchens/Prokitchens-scripts, fais un git pull. Remplace le destinataire du digest par prenom.nom@prokitchens.com dans .github/workflows/weekly-digest.yml (NOTIFICATION_EMAIL_TO) et dans la variable Vercel NOTIFICATION_EMAIL_TO du projet prokitchens (production), sans afficher de cle. Verifie d'abord que le domaine prokitchens.com est verifie dans Resend, sinon previens-moi que seul sales.fr peut recevoir. Puis commit, push, et lance le digest en dry_run=true. »

Le SOP complet (etat du transfert, depannage) a ete partage par Maxime.
