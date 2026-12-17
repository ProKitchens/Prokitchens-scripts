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

Le SOP complet (etat du transfert, depannage) a ete partage par Maxime.
