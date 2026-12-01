#!/usr/bin/env bash
set -Eeuo pipefail

ENV_FILE="${AIHESEURAIN_ENV_FILE:-/etc/aiheseurain.env}"

if [[ ! -f "$ENV_FILE" || ! -r "$ENV_FILE" ]]; then
    echo "Virhe: ympäristötiedostoa ei löydy tai sitä ei voi lukea: $ENV_FILE" >&2
    exit 1
fi

# Token sisältävän tiedoston ei pidä olla ryhmän tai muiden käyttäjien luettavissa.
FILE_MODE="$(stat -c '%a' "$ENV_FILE")"
if (( (8#$FILE_MODE & 077) != 0 )); then
    echo "Virhe: $ENV_FILE käyttöoikeuksien tulee olla 600 (tai tiukemmat)." >&2
    exit 1
fi

# Tiedosto on ylläpitäjän hallitsema Bash-asetustiedosto, ei epäluotettua syötettä.
# shellcheck source=/dev/null
source "$ENV_FILE"

: "${GITHUB_TOKEN:?GITHUB_TOKEN puuttuu ympäristötiedostosta}"
: "${GITHUB_REPOSITORY:?GITHUB_REPOSITORY puuttuu ympäristötiedostosta}"
: "${GITHUB_WORKFLOW:?GITHUB_WORKFLOW puuttuu ympäristötiedostosta}"
: "${GITHUB_BRANCH:?GITHUB_BRANCH puuttuu ympäristötiedostosta}"
: "${GITHUB_API_URL:?GITHUB_API_URL puuttuu ympäristötiedostosta}"

if [[ ! "$GITHUB_REPOSITORY" =~ ^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$ ]]; then
    echo "Virhe: GITHUB_REPOSITORY ei ole muodossa omistaja/repositorio." >&2
    exit 1
fi

if [[ ! "$GITHUB_WORKFLOW" =~ ^[A-Za-z0-9_.-]+\.ya?ml$ ]]; then
    echo "Virhe: GITHUB_WORKFLOW pitää olla työnkulkutiedoston nimi (esim. queue-check.yml)." >&2
    exit 1
fi

if [[ ! "$GITHUB_BRANCH" =~ ^[A-Za-z0-9._/-]+$ ]]; then
    echo "Virhe: GITHUB_BRANCH sisältää kiellettyjä merkkejä." >&2
    exit 1
fi

if [[ ! "$GITHUB_API_URL" =~ ^https://[^[:space:]]+$ ]]; then
    echo "Virhe: GITHUB_API_URL pitää olla HTTPS-osoite." >&2
    exit 1
fi

GITHUB_API_URL="${GITHUB_API_URL%/}"
REQUEST_URL="${GITHUB_API_URL}/repos/${GITHUB_REPOSITORY}/actions/workflows/${GITHUB_WORKFLOW}/dispatches"
REQUEST_BODY="$(printf '{"ref":"%s","inputs":{"trigger_type":"scheduled"}}' "$GITHUB_BRANCH")"

HTTP_STATUS="$(curl \
    --silent \
    --show-error \
    --output /dev/null \
    --write-out '%{http_code}' \
    --connect-timeout 10 \
    --max-time 30 \
    --request POST \
    --header 'Accept: application/vnd.github+json' \
    --header @<(printf 'Authorization: Bearer %s\n' "$GITHUB_TOKEN") \
    --header 'X-GitHub-Api-Version: 2022-11-28' \
    --header 'Content-Type: application/json' \
    "$REQUEST_URL" \
    --data "$REQUEST_BODY")"

if [[ "$HTTP_STATUS" != "204" ]]; then
    echo "Virhe: GitHubin workflow-käynnistyspyyntö palautti HTTP-tilan $HTTP_STATUS (odotettiin 204)." >&2
    exit 1
fi

printf 'Aiheseuraimen jonotarkistuksen käynnistyspyyntö lähetetty: %s (%s).\n' \
    "$GITHUB_REPOSITORY" "$GITHUB_WORKFLOW"
