#!/usr/bin/env bash
# A LANCER PAR MAXIME (une fois) : bash ~/passation-sales/1_migrer_vercel.sh
# Copie les variables manquantes de ~/prokitchens-app/.env.local et ~/prokitchens-short-term/.env.local
# vers les projets Vercel de la team pro-kitchens1 (compte sales). Les valeurs ne s'affichent jamais.
# Cree aussi les projets prokitchens-short-term et prokitchens-timeline sur le compte sales.
set -euo pipefail
SCOPE=pro-kitchens1
vercel whoami

push_vars () { # $1=dossier  $2=fichier env  $3..=noms
  local dir=$1 file=$2; shift 2
  cd "$dir"
  for name in "$@"; do
    val=$(grep -E "^${name}=" "$file" | head -1 | cut -d= -f2- | sed -e 's/^"//' -e 's/"$//')
    if [ -z "$val" ]; then echo "  - $name : absent, ignore"; continue; fi
    for env in production preview; do
      vercel env rm "$name" "$env" --yes --scope $SCOPE >/dev/null 2>&1 || true
      printf '%s' "$val" | vercel env add "$name" "$env" --scope $SCOPE >/dev/null
    done
    echo "  + $name"
  done
}

echo "== prokitchens-app -> projet prokitchens"
cd ~/prokitchens-app && vercel link --yes --scope $SCOPE --project prokitchens
push_vars ~/prokitchens-app .env.local AI_PROXY_KEY AI_PROXY_URL CRON_SECRET GOOGLE_PLACES_API_KEY GROQ_API_KEY INSEE_API_KEY NOTIFICATION_EMAIL_TO RESEND_API_KEY LOCAL_TENDERS_PARIS_ENABLED LOCAL_TENDERS_LYON_ENABLED LOCAL_TENDERS_MARSEILLE_ENABLED LOCAL_TENDERS_LILLE_ENABLED
printf '%s' "https://prokitchens-nine.vercel.app" | vercel env add NEXT_PUBLIC_SITE_URL production --scope $SCOPE >/dev/null 2>&1 || true

echo "== prokitchens-short-term -> nouveau projet prokitchens-short-term"
cd ~/prokitchens-short-term && vercel link --yes --scope $SCOPE --project prokitchens-short-term
push_vars ~/prokitchens-short-term .env.local RESEND_API_KEY SALES_EMAIL_TO
vercel deploy --prod --scope $SCOPE

echo "== prokitchens-timeline -> nouveau projet prokitchens-timeline"
cd ~/prokitchens-timeline && mv .vercel .vercel.ancien-compte 2>/dev/null || true
vercel link --yes --scope $SCOPE --project prokitchens-timeline
vercel deploy --prod --scope $SCOPE

echo "== redeploiement prokitchens"
cd ~/prokitchens-app && vercel deploy --prod --scope $SCOPE
echo "OK. Verifier /status sur l'app. Ensuite : Vercel > chaque nouveau projet > Settings > Git > connecter le repo ProKitchens correspondant."
