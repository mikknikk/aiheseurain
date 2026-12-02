#!/bin/sh
set -eu

ENV_FILE=${AIHESEURAIN_ENV_FILE:-/etc/aiheseurain.env}

if [ ! -f "$ENV_FILE" ] || [ ! -r "$ENV_FILE" ]; then
    echo "Virhe: ympäristötiedostoa ei löydy tai sitä ei voi lukea: $ENV_FILE" >&2
    exit 1
fi

# Token-tiedostossa ei saa olla ryhmän tai muiden käyttäjien oikeuksia.
FILE_MODE=$(stat -c '%a' "$ENV_FILE") || {
    echo "Virhe: ympäristötiedoston käyttöoikeuksia ei voitu tarkistaa." >&2
    exit 1
}
case "$FILE_MODE" in
    *[1-7][0-7]|*[0-7][1-7])
        echo "Virhe: $ENV_FILE käyttöoikeuksien tulee olla 600 (tai tiukemmat)." >&2
        exit 1
        ;;
esac

# Asetustiedosto on ylläpitäjän hallitsema shell-määritystiedosto.
. "$ENV_FILE"

: "${GITHUB_TOKEN:?GITHUB_TOKEN puuttuu ympäristötiedostosta}"
: "${GITHUB_REPOSITORY:?GITHUB_REPOSITORY puuttuu ympäristötiedostosta}"
: "${GITHUB_WORKFLOW:?GITHUB_WORKFLOW puuttuu ympäristötiedostosta}"
: "${GITHUB_BRANCH:?GITHUB_BRANCH puuttuu ympäristötiedostosta}"
: "${GITHUB_API_URL:?GITHUB_API_URL puuttuu ympäristötiedostosta}"

case "$GITHUB_REPOSITORY" in
    */*) REPOSITORY_OWNER=${GITHUB_REPOSITORY%%/*}; REPOSITORY_NAME=${GITHUB_REPOSITORY#*/} ;;
    *) echo "Virhe: GITHUB_REPOSITORY ei ole muodossa omistaja/repositorio." >&2; exit 1 ;;
esac
case "$REPOSITORY_OWNER/$REPOSITORY_NAME" in
    *[!A-Za-z0-9_.\-/]*|/*|*/|*/*/*)
        echo "Virhe: GITHUB_REPOSITORY ei ole kelvollinen omistaja/repositorio." >&2
        exit 1
        ;;
esac

case "$GITHUB_WORKFLOW" in
    *.yml|*.yaml) ;;
    *) echo "Virhe: GITHUB_WORKFLOW pitää olla työnkulkutiedoston nimi (esim. queue-check.yml)." >&2; exit 1 ;;
esac
case "$GITHUB_WORKFLOW" in
    *[!A-Za-z0-9_.-]*)
        echo "Virhe: GITHUB_WORKFLOW sisältää kiellettyjä merkkejä." >&2
        exit 1
        ;;
esac

case "$GITHUB_BRANCH" in
    ''|*[!A-Za-z0-9._/-]*)
        echo "Virhe: GITHUB_BRANCH sisältää kiellettyjä merkkejä." >&2
        exit 1
        ;;
esac
case "$GITHUB_API_URL" in
    https://?*) ;;
    *) echo "Virhe: GITHUB_API_URL pitää olla HTTPS-osoite." >&2; exit 1 ;;
esac
case "$GITHUB_API_URL" in
    *[!A-Za-z0-9:/._-]*)
        echo "Virhe: GITHUB_API_URL sisältää kiellettyjä merkkejä." >&2
        exit 1
        ;;
esac

GITHUB_API_URL=\${GITHUB_API_URL%/}

# Kirjoitetaan Authorization-otsake vain tilapäiseen, vain käyttäjän luettavaan tiedostoon.
umask 077
HEADER_FILE=$(mktemp "\${TMPDIR:-/tmp}/aiheseurain-header.XXXXXX") || {
    echo "Virhe: väliaikaista otsaketiedostoa ei voitu luoda." >&2
    exit 1
}
trap 'rm -f "$HEADER_FILE"' 0
trap 'exit 1' HUP INT TERM
printf 'Authorization: Bearer %s\n' "$GITHUB_TOKEN" > "$HEADER_FILE"

dispatch_workflow() {
    WORKFLOW_FILE=$1
    REQUEST_BODY=$2
    REQUEST_URL="\${GITHUB_API_URL}/repos/\${GITHUB_REPOSITORY}/actions/workflows/\${WORKFLOW_FILE}/dispatches"

    HTTP_STATUS=$(curl \
        --silent \
        --show-error \
        --output /dev/null \
        --write-out '%{http_code}' \
        --connect-timeout 10 \
        --max-time 30 \
        --request POST \
        --header 'Accept: application/vnd.github+json' \
        --header "@$HEADER_FILE" \
        --header 'X-GitHub-Api-Version: 2022-11-28' \
        --header 'Content-Type: application/json' \
        "$REQUEST_URL" \
        --data "$REQUEST_BODY") || {
            echo "Virhe: yhteys GitHub API:in epäonnistui työnkululle $WORKFLOW_FILE." >&2
            return 1
        }

    if [ "$HTTP_STATUS" != "204" ]; then
        echo "Virhe: työnkulun $WORKFLOW_FILE käynnistyspyyntö palautti HTTP-tilan $HTTP_STATUS (odotettiin 204)." >&2
        return 1
    fi

    printf 'Aiheseuraimen työnkulun käynnistyspyyntö lähetetty: %s (%s).\n' \
        "$GITHUB_REPOSITORY" "$WORKFLOW_FILE"
}

# Jonon tarkistus ensin; sen jälkeen julkaistaan mahdolliset aiemmin hyväksytyt aineistot.
dispatch_workflow "$GITHUB_WORKFLOW" \
    "$(printf '{"ref":"%s","inputs":{"trigger_type":"scheduled"}}' "$GITHUB_BRANCH")"
dispatch_workflow "publish-pages.yml" \
    "$(printf '{"ref":"%s","inputs":{"confirm_publication":true}}' "$GITHUB_BRANCH")"
