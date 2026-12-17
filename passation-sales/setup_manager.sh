#!/usr/bin/env bash
# A LANCER PAR LE MANAGER dans SON Jupyter (Terminal) : bash setup_manager.sh
# Pre-requis : etre connecte au compte sales.fr@prokitchens.com dans le navigateur (GitHub + Vercel).
set -euo pipefail
cd ~
echo "1/5 Connexion GitHub (compte ProKitchens) - suivre le lien affiche"
gh auth status >/dev/null 2>&1 || gh auth login --hostname github.com --git-protocol https --web
gh auth setup-git
# Commits signes au nom du compte GitHub ProKitchens : sinon Vercel (plan Hobby) bloque le deploiement
GH_ID=$(gh api user -q .id); GH_LOGIN=$(gh api user -q .login)
git config --global user.name "$GH_LOGIN"
git config --global user.email "${GH_ID}+${GH_LOGIN}@users.noreply.github.com"
echo "  identite git : $(git config --global user.email)"

echo "2/5 Recuperation des projets"
mkdir -p ~/prokitchens && cd ~/prokitchens
for r in Prokitchens Prokitchens-scripts prokitchens-short-term prokitchens-timeline; do
  if [ -d "$r" ]; then git -C "$r" pull --ff-only; else gh repo clone ProKitchens/$r; fi
done

echo "3/5 Connexion Vercel (team pro-kitchens1)"
command -v vercel >/dev/null || npm i -g vercel
vercel whoami >/dev/null 2>&1 || vercel login

echo "4/5 Liaison des projets + variables d'env locales"
for p in Prokitchens:prokitchens prokitchens-short-term:prokitchens-short-term prokitchens-timeline:prokitchens-timeline; do
  d=${p%%:*}; proj=${p##*:}
  (cd "$d" && vercel link --yes --scope pro-kitchens1 --project "$proj" && vercel env pull .env.local --yes --scope pro-kitchens1 && npm install --silent) || echo "  ! $d a verifier"
done
(cd Prokitchens-scripts && [ -f requirements.txt ] && pip install -q -r requirements.txt) || true

echo "5/5 Claude Code"
command -v claude >/dev/null || npm i -g @anthropic-ai/claude-code
echo "Termine. Projets dans ~/prokitchens. Pour modifier un outil : cd ~/prokitchens/<projet> && claude"
