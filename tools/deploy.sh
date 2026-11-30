#!/bin/sh
# New Netlify site per version, deploy by site ID (never rely on folder linking).
# usage: deploy.sh <deploy_dir> <site-name-prefix>   -> prints URL and site id
set -e
DIR="$1"; PFX="$2"
N="$PFX-$(openssl rand -hex 3)"
netlify sites:create --name "$N" --disable-linking >/dev/null 2>&1
ID=$(netlify api listSites 2>/dev/null | python3 -c "import json,sys;print([s['id'] for s in json.load(sys.stdin) if s['name']=='$N'][0])")
netlify deploy --no-build --dir "$DIR" --prod --site "$ID" | grep -E "Production URL"
echo "site id $ID"
# redeploy later: netlify deploy --no-build --dir <dir> --prod --site <ID>
