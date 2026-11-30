#!/usr/bin/env bash
# Proves WC186-R009 (ADR-060) against the real, pinned Keycloak and a real PostgreSQL, all in Docker:
#   the Founder signs in with Google alone, a Founder write needs a fresh Google re-sign-in that goes straight to
#   Google's account chooser, and a deployment (the real Terraform migration job script) never removes a user.
#
#   scripts/keycloak_google_signin_proof.sh [--keep]
#
# Google itself cannot be reached from here. A second realm ("standin") in the same Keycloak plays Google as an
# OpenID Connect identity provider under the alias "google", with the same trust, prompt and first-login flow settings
# as the Terraform "google" provider. That proves Keycloak's brokering, linking, claims, import and survival behaviour.
# It does NOT prove what Google's own chooser looks like or that Google honours prompt=select_account; only a live
# Demo read-back shows that.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
KEEP=0
[[ "${1:-}" == "--keep" ]] && KEEP=1

KC_IMAGE="$(grep -o 'quay.io/keycloak/keycloak@sha256:[0-9a-f]*' "$ROOT/docker-compose.yml" | head -1)"
PG_IMAGE="postgres:16-alpine"
TF_IMAGE="hashicorp/terraform:1.9"
TS_IMAGE="$(docker images --format '{{.Repository}}:{{.Tag}}' | grep validation-runner-typescript | head -1 || true)"
TF_MAIN="$ROOT/infrastructure/terraform/phase2/modules/workload/main.tf"
TF_GOOGLE="$ROOT/infrastructure/terraform/phase2/modules/workload/google.tf"
SUFFIX="$$"
NET="kc-signin-proof-$SUFFIX"
PG="kc-signin-pg-$SUFFIX"
KCS="kc-signin-server-$SUFFIX"
WORK="$ROOT/.signin-proof-work-$SUFFIX"
mkdir -p "$WORK"
ADMIN_PASSWORD="proof-admin-only"
CLIENT_SECRET="proof-web-client-secret"
FOUNDER_EMAIL="founder@example.org"
CUSTOMER_EMAIL="customer@example.org"
STANDIN_PASSWORD="Standin-proof-only-1!"
REDIRECT_URI="http://localhost:3000/api/auth/callback/keycloak"

cleanup() {
  if [[ "$KEEP" == 0 ]]; then
    docker rm -f "$KCS" "$PG" >/dev/null 2>&1 || true
    docker network rm "$NET" >/dev/null 2>&1 || true
    rm -rf "$WORK"
  fi
}
trap cleanup EXIT

fail() { echo "FAIL: $*" >&2; docker logs "$KCS" 2>&1 | grep -E "ERROR|WARN" | tail -8 >&2 || true; exit 1; }
b64url_decode() { local s="${1//-/+}"; s="${s//_//}"; while (( ${#s} % 4 )); do s+="="; done; printf '%s' "$s" | base64 -d; }
claims() { b64url_decode "$(cut -d. -f2 <<<"$1")"; }

echo "== Rendering the real migration job script and realm from the Terraform module"
mkdir -p "$WORK/tf"
{
  cat <<'HCL'
variable "environment" { default = "demo" }
variable "google_login_enabled" { default = true }
variable "facebook_login_enabled" { default = false }
variable "acceptance_provisioner_enabled" { default = false }
variable "auth_preview_origin" { default = null }
variable "platform_access" {
  default = { founders = [{ email = "founder@example.org" }] }
}
locals {
  service_urls                          = { web = "http://localhost:3000" }
  facebook_identity_providers           = []
  acceptance_synthetic_idp_mappers      = []
  acceptance_provisioner_clients        = []
  acceptance_provisioner_realm_roles    = []
  acceptance_provisioner_users          = []
  acceptance_provisioner_realm_settings = {}
HCL
  sed -n '/^  google_identity_providers = /,/^  }\] : \[\]$/p' "$TF_GOOGLE"
  sed -n '/^  keycloak_founder_users = \[/,/^  keycloak_migration_optional_secrets = /p' "$TF_MAIN" | sed '$d'
  echo '  keycloak_job_script = <<-EOT'
  awk '/resource "azurerm_container_app_job" "keycloak_migration"/{f=1} f&&/args = \[<<-EOT/{g=1;next} g&&/^      EOT$/{exit} g{print}' "$TF_MAIN"
  echo '  EOT'
  echo '}'
  echo 'output "script" { value = local.keycloak_job_script }'
  echo 'output "founder_id" { value = local.keycloak_founder_users[0].id }'
} > "$WORK/tf/main.tf"
tf() { docker run --rm --user "$(id -u):$(id -g)" -e TF_IN_AUTOMATION=1 -e HOME=/tmp -v "$WORK/tf:/w" -w /w "$TF_IMAGE" "$@"; }
tf init -input=false -no-color >/dev/null
tf apply -auto-approve -no-color >/dev/null
tf output -raw script > "$WORK/job.sh"
FOUNDER_ID="$(tf output -raw founder_id)"
[[ -s "$WORK/job.sh" ]] || fail "the migration job script did not render"
grep -q 'resolve_placeholders' "$WORK/job.sh" || fail "rendered script is not the ADR-060 migration script"
chmod a+r "$WORK/job.sh"

echo "== Starting PostgreSQL ($PG_IMAGE) and the Keycloak network"
docker network create "$NET" >/dev/null
docker run -d --name "$PG" --network "$NET" -e POSTGRES_PASSWORD=pw "$PG_IMAGE" >/dev/null
for _ in $(seq 40); do docker exec "$PG" pg_isready -U postgres >/dev/null 2>&1 && break; sleep 1; done
pg() { docker exec -i "$PG" psql -U postgres -v ON_ERROR_STOP=1 -q "$@"; }
reset_database() {
  pg -c "DROP DATABASE IF EXISTS waooaw_keycloak WITH (FORCE)" -c "CREATE DATABASE waooaw_keycloak"
}
reset_database

KC_ENV=(-e KC_DB=postgres -e KC_DB_URL_HOST="$PG" -e KC_DB_URL_DATABASE=waooaw_keycloak -e KC_DB_USERNAME=postgres -e KC_DB_PASSWORD=pw
  -e KC_DB_POOL_INITIAL_SIZE=1 -e KC_DB_POOL_MIN_SIZE=1 -e KC_DB_POOL_MAX_SIZE=5
  -e KC_SPI_CONNECTIONS_JPA_QUARKUS_MIGRATION_STRATEGY=update -e KC_SPI_CONNECTIONS_JPA_QUARKUS_INITIALIZE_EMPTY=true)
JOB_ENV=(-e KEYCLOAK_CLIENT_SECRET="$CLIENT_SECRET" -e DEMO_FOUNDER_PASSWORD="Demo-founder-proof-1!" -e GOOGLE_CLIENT_ID=proof-google-id
  -e GOOGLE_CLIENT_SECRET=proof-google-secret -e BP_IDENTITY_READER_CLIENT_SECRET=proof-reader -e BP_IDENTITY_LIFECYCLE_WRITER_CLIENT_SECRET=proof-writer)

# The deployed job: the exact script Terraform renders, in the exact image, against the database.
run_job() {
  docker run --rm --network "$NET" "${KC_ENV[@]}" "${JOB_ENV[@]}" -v "$WORK/job.sh:/job.sh:ro" --entrypoint /bin/bash "$KC_IMAGE" /job.sh
}

PORT=""
KC=""
start_server() {
  docker rm -f "$KCS" >/dev/null 2>&1 || true
  docker run -d --name "$KCS" --network "$NET" -p 127.0.0.1::8080 "${KC_ENV[@]}" \
    -e KEYCLOAK_ADMIN=admin -e KEYCLOAK_ADMIN_PASSWORD="$ADMIN_PASSWORD" \
    "$KC_IMAGE" start-dev --http-enabled=true --hostname-strict=false >/dev/null
  PORT="$(docker port "$KCS" 8080/tcp | head -1 | sed 's/.*://')"
  KC="http://localhost:$PORT"
  for _ in $(seq 120); do
    curl -sf "$KC/realms/waooaw/.well-known/openid-configuration" >/dev/null 2>&1 && return 0
    docker inspect -f '{{.State.Running}}' "$KCS" | grep -q true || { docker logs "$KCS" | tail -30; fail "keycloak exited"; }
    sleep 2
  done
  fail "realm waooaw never became ready"
}
admin_token() {
  curl -sf -d client_id=admin-cli -d username=admin -d "password=$ADMIN_PASSWORD" -d grant_type=password \
    "$KC/realms/master/protocol/openid-connect/token" | jq -r .access_token
}
api() { local m="$1" p="$2"; shift 2; curl -sf -X "$m" -H "Authorization: Bearer $(admin_token)" -H 'Content-Type: application/json' "$KC/admin/realms$p" "$@"; }

# Google stand-in: realm "standin" with a Google-like account list, registered as the identity provider "google".
use_google_standin() {
  api GET /standin >/dev/null 2>&1 || {
    api POST "" -d '{"realm":"standin","enabled":true,"sslRequired":"none"}'
    api POST /standin/clients -d "$(jq -n --arg s "$CLIENT_SECRET" \
      '{clientId:"waooaw-broker",secret:$s,publicClient:false,standardFlowEnabled:true,redirectUris:["http://localhost:*"]}')"
    for email in "$FOUNDER_EMAIL" "$CUSTOMER_EMAIL"; do
      api POST /standin/users -d "$(jq -n --arg e "$email" --arg p "$STANDIN_PASSWORD" \
        '{username:$e,email:$e,enabled:true,emailVerified:true,firstName:"Stand",lastName:"In",credentials:[{type:"password",value:$p,temporary:false}]}')"
    done
  }
  local flow
  flow="$(api GET /waooaw/identity-provider/instances/google | jq -r .firstBrokerLoginFlowAlias)"
  api DELETE /waooaw/identity-provider/instances/google
  api POST /waooaw/identity-provider/instances -d "$(jq -n --arg flow "$flow" --arg auth "$KC/realms/standin/protocol/openid-connect/auth" \
    --arg s "$CLIENT_SECRET" '{alias:"google",providerId:"oidc",enabled:true,trustEmail:true,storeToken:false,firstBrokerLoginFlowAlias:$flow,
      config:{authorizationUrl:$auth,tokenUrl:"http://localhost:8080/realms/standin/protocol/openid-connect/token",
      jwksUrl:"http://localhost:8080/realms/standin/protocol/openid-connect/certs",useJwksUrl:"true",validateSignature:"true",
      clientId:"waooaw-broker",clientSecret:$s,clientAuthMethod:"client_secret_post",
      defaultScope:"openid email profile",prompt:"select_account",syncMode:"IMPORT"}}')"
}

html_action() { grep -o '<form[^>]*action="[^"]*"' "$1" | head -1 | sed 's/.*action="//;s/"$//;s/&amp;/\&/g'; }
hop() {
  STATUS="$(curl -s -o "$WORK/page.html" -D "$WORK/hdr" -w '%{http_code}' -b "$1" -c "$1" "$2")"
  LOCATION="$(grep -i '^location:' "$WORK/hdr" | tr -d '\r' | sed 's/^[Ll]ocation: *//' || true)"
}

# google_login JAR EXTRA_QUERY STANDIN_USER -> ACCESS_TOKEN, ID_TOKEN, HOPS (every URL visited), SEEN (pages shown)
google_login() {
  local jar="$1" extra="$2" suser="$3" verifier challenge state="st$RANDOM" url action code i
  verifier="$(head -c 48 /dev/urandom | base64 | tr '+/' '-_' | tr -d '=\n')"
  challenge="$(printf '%s' "$verifier" | openssl dgst -sha256 -binary | base64 | tr '+/' '-_' | tr -d '=\n')"
  url="$KC/realms/waooaw/protocol/openid-connect/auth?client_id=waooaw-web&response_type=code&scope=openid%20profile%20email&state=$state&nonce=n$RANDOM&code_challenge=$challenge&code_challenge_method=S256&redirect_uri=$(jq -rn --arg u "$REDIRECT_URI" '$u|@uri')${extra:+&$extra}"
  HOPS=""; SEEN=""
  for i in $(seq 25); do
    if [[ "$url" == "$REDIRECT_URI"* ]]; then
      [[ "$url" == *"state=$state"* ]] || fail "state mismatch in $url"
      code="$(sed -n 's/.*[?&]code=\([^&]*\).*/\1/p' <<<"$url")"
      [[ -n "$code" ]] || fail "redirect without a code: $url"
      local reply
      reply="$(curl -sf "$KC/realms/waooaw/protocol/openid-connect/token" -d grant_type=authorization_code -d client_id=waooaw-web \
        -d client_secret="$CLIENT_SECRET" -d code="$code" -d code_verifier="$verifier" --data-urlencode "redirect_uri=$REDIRECT_URI")"
      ACCESS_TOKEN="$(jq -r .access_token <<<"$reply")"; ID_TOKEN="$(jq -r .id_token <<<"$reply")"
      return 0
    fi
    HOPS+="$url"$'\n'
    hop "$jar" "$url"
    if [[ "$STATUS" =~ ^30 ]]; then url="$LOCATION"; continue; fi
    [[ "$STATUS" == 200 ]] || { head -c 500 "$WORK/page.html"; fail "unexpected HTTP $STATUS at $url"; }
    if grep -q 'name="password"' "$WORK/page.html"; then
      if [[ "$url" == *"/realms/standin/"* ]]; then
        SEEN+=" STANDIN_LOGIN"
        action="$(html_action "$WORK/page.html")"
        STATUS="$(curl -s -o "$WORK/page.html" -D "$WORK/hdr" -w '%{http_code}' -b "$jar" -c "$jar" "$action" \
          --data-urlencode "username=$suser" --data-urlencode "password=$STANDIN_PASSWORD" --data-urlencode "credentialId=")"
        LOCATION="$(grep -i '^location:' "$WORK/hdr" | tr -d '\r' | sed 's/^[Ll]ocation: *//' || true)"
        [[ "$STATUS" =~ ^30 ]] || fail "the stand-in rejected the sign-in (HTTP $STATUS)"
        url="$LOCATION"; continue
      fi
      SEEN+=" KEYCLOAK_PASSWORD_PAGE"
      return 2
    fi
    head -c 800 "$WORK/page.html"; fail "unrecognised page at $url"
  done
  fail "sign-in did not finish; hops: $HOPS"
}

has_step_up() { # mirrors PlatformRoles.HasStepUp: fresh, and strong method OR (Founder on the access list with a Google sign-in)
  claims "$ACCESS_TOKEN" | jq -e --argjson now "${NOW:-$(date +%s)}" --arg founders "$FOUNDER_EMAIL" '
    ((.auth_time // 0) as $t | ($now - $t) >= -30 and ($now - $t) <= 300) as $fresh
    | ((.acr == "2" or .acr == "3" or .acr == "urn:waooaw:aal2" or .acr == "urn:waooaw:aal3")
        and ([.amr] | flatten | map(tostring | split(" ")) | flatten | any(. == "mfa" or . == "otp" or . == "webauthn"))) as $strong
    | (.idp == "google" and .email_verified == true and ((.email // "") | ascii_downcase) == $founders) as $founderGoogle
    | $fresh and ($strong or $founderGoogle)' >/dev/null
}
old_rule() {
  claims "$ACCESS_TOKEN" | jq -e '(.acr == "2" or .acr == "3") and ([.amr] | flatten | map(tostring) | any(. == "mfa" or . == "otp" or . == "webauthn"))' >/dev/null
}
tok() { claims "$ACCESS_TOKEN" | jq -r "$1"; }
show() { claims "$ACCESS_TOKEN" | jq -c '{sub,idp,email,email_verified,acr,amr,auth_time}'; }
user_by_email() { api GET "/waooaw/users?email=$1&exact=true"; }

echo "== 1. First deployment on an empty database: the real job creates the realm and the Founder user"
run_job > "$WORK/job1.log" 2>&1 || { tail -40 "$WORK/job1.log"; fail "first migration job failed"; }
grep -q 'does not exist yet' "$WORK/job1.log" || fail "first job should report there is no realm yet"
grep -q "User $FOUNDER_EMAIL will be created" "$WORK/job1.log" || fail "the Founder user was not provisioned from the access list"
grep -q "Realm 'waooaw' imported" "$WORK/job1.log" || fail "no 'Realm imported' line in the job log"
grep -q 'Every imported user is present after the import' "$WORK/job1.log" || fail "the job did not read the users back"
start_server
use_google_standin
FOUNDER_USER="$(user_by_email "$FOUNDER_EMAIL")"
[[ "$(jq -r '.[0].id' <<<"$FOUNDER_USER")" == "$FOUNDER_ID" ]] || fail "Founder user id is not the deterministic id $FOUNDER_ID"
[[ "$(api GET "/waooaw/users/$FOUNDER_ID/credentials" | jq length)" == 0 ]] || fail "the Founder user must have no credentials"

echo "== 2. The Founder signs in with Google alone (the web's Google sign-in parameters)"
JAR="$WORK/founder.jar"
google_login "$JAR" "kc_idp_hint=google&prompt=select_account&max_age=0" "$FOUNDER_EMAIL"
echo "   hops: $(wc -l <<<"$HOPS") pages:$SEEN"; show
[[ "$SEEN" == *STANDIN_LOGIN* && "$SEEN" != *KEYCLOAK_PASSWORD_PAGE* ]] || fail "Google alone must be enough; saw:$SEEN"
[[ "$(tok .sub)" == "$FOUNDER_ID" ]] || fail "token subject must be the deterministic Founder id"
[[ "$(tok .idp)" == google && "$(tok .email)" == "$FOUNDER_EMAIL" && "$(tok .email_verified)" == true ]] || fail "token lacks the Google sign-in claims"
[[ "$(api GET "/waooaw/users/$FOUNDER_ID/federated-identity" | jq -r '.[0].identityProvider')" == google ]] || fail "Founder user was not linked to Google"
[[ "$(api GET "/waooaw/users/$FOUNDER_ID/credentials" | jq length)" == 0 ]] || fail "Google sign-in must not create a password"
FIRST_AUTH_TIME="$(tok .auth_time)"
FIRST_ID_TOKEN="$ID_TOKEN"
old_rule && fail "precondition: a Google-only token does not meet the old password-and-authenticator rule"
echo "   Google-only token fails the old rule (as expected) and the Founder user has no credentials"

echo "== 3. The old step-up request, from a Google session, shows the Keycloak password page (the defect)"
google_login "$JAR" "prompt=login&max_age=0&acr_values=2" "$FOUNDER_EMAIL" && fail "old step-up unexpectedly stayed on Google" || [[ "$SEEN" == *KEYCLOAK_PASSWORD_PAGE* ]] || fail "expected the Keycloak password page; saw:$SEEN"
echo "   reproduced: old parameters end on the Keycloak password page"

echo "== 4. The authorize request the web now builds for a Google-signed Founder"
if [[ -n "$TS_IMAGE" ]]; then
  cat > "$WORK/web-proof.env" <<EOF
WAOOAW_KEYCLOAK_PROOF_ISSUER=$KC/realms/waooaw
WAOOAW_KEYCLOAK_PROOF_ID_TOKEN=$FIRST_ID_TOKEN
WAOOAW_KEYCLOAK_PROOF_OUT=/tmp/web-signin-proof/authorize-urls.json
KEYCLOAK_CLIENT_SECRET=$CLIENT_SECRET
EOF
  docker run --rm --network host --user "$(id -u):$(id -g)" -e HOME=/tmp --env-file "$WORK/web-proof.env" -v "$ROOT":/repo:ro -v "$WORK":/out "$TS_IMAGE" bash -c '
    rm -rf /tmp/web-signin-proof && mkdir -p /tmp/web-signin-proof/src && cd /repo && tar --exclude=node_modules --exclude=.next -cf - web | tar -xf - -C /tmp/web-signin-proof/src \
    && cd /tmp/web-signin-proof/src/web && ln -s /opt/waooaw-web/node_modules node_modules \
    && npx jest --ci route.keycloak-proof 2>&1 | tail -40; code=${PIPESTATUS[0]}; cp /tmp/web-signin-proof/authorize-urls.json /out/ 2>/dev/null; exit $code' \
    || fail "the web authorize-URL proof against the real Keycloak failed"
  jq -e '.googleSession.query.kc_idp_hint == "google" and .googleSession.query.prompt == "select_account login" and .googleSession.query.max_age == "0" and (.googleSession.query | has("acr_values") | not)' "$WORK/authorize-urls.json" >/dev/null \
    || fail "web authorize URL for a Google session is wrong: $(jq -c .googleSession.query "$WORK/authorize-urls.json")"
  jq -e '.passwordSession.query.acr_values == "2" and (.passwordSession.query | has("kc_idp_hint") | not)' "$WORK/authorize-urls.json" >/dev/null \
    || fail "web authorize URL for a password session must keep the existing step-up"
  jq -e '(.googleSession.firstHop.status | IN(302, 303)) and (.googleSession.firstHop.location | test("/realms/waooaw/broker/google/login"))' "$WORK/authorize-urls.json" >/dev/null \
    || fail "the web authorize URL did not go straight to the Google broker login (no Keycloak password page): $(jq -c .googleSession.firstHop "$WORK/authorize-urls.json")"
  WEB_EXTRA="$(jq -r '.googleSession.query | {kc_idp_hint,prompt,max_age} | to_entries | map("\(.key)=\(.value|@uri)") | join("&")' "$WORK/authorize-urls.json")"
  echo "   web query: $WEB_EXTRA"
else
  echo "   (no validation-runner-typescript image; using the documented query instead)"
  WEB_EXTRA="kc_idp_hint=google&prompt=select_account%20login&max_age=0"
fi

echo "== 5. Step-up from a live SSO session: straight to Google, no Keycloak page, a fresh auth_time, HasStepUp met"
sleep 2
google_login "$JAR" "$WEB_EXTRA" "$FOUNDER_EMAIL"
echo "   pages:$SEEN"; show
FIRST_HOP="$(head -1 <<<"$HOPS")"
STANDIN_HOP="$(grep -m1 '/realms/standin/protocol/openid-connect/auth' <<<"$HOPS" || true)"
[[ "$(sed -n 2p <<<"$HOPS")" == "$KC/realms/waooaw/broker/google/login"* ]] || fail "step-up must go straight to the Google broker; hops: $HOPS"
grep -q 'login-actions/authenticate' <<<"$HOPS" && fail "step-up must never reach the Keycloak sign-in form; hops: $HOPS"
[[ "$SEEN" != *KEYCLOAK_PASSWORD_PAGE* ]] || fail "step-up must never show the Keycloak password page"
[[ -n "$STANDIN_HOP" ]] || fail "step-up never reached Google; hops: $HOPS"
[[ "$STANDIN_HOP" == *"prompt=select_account"* ]] || fail "Google must be asked for its account chooser (prompt=select_account): $STANDIN_HOP"
(( $(tok .auth_time) > FIRST_AUTH_TIME )) || fail "a live session must not satisfy the step-up: auth_time did not move"
[[ "$(tok .sub)" == "$FOUNDER_ID" ]] || fail "step-up changed the subject"
has_step_up || fail "the Founder's fresh Google sign-in does not satisfy HasStepUp: $(show)"
echo "   Founder step-up satisfies HasStepUp; first request: ${FIRST_HOP%%\?*}"
NOW=$(( $(date +%s) + 360 )) has_step_up && fail "a Google sign-in older than five minutes must not satisfy HasStepUp"
echo "   the same token six minutes later does not"

echo "== 6. A different Google user (not on the access list) does not get the step-up"
JAR2="$WORK/customer.jar"
google_login "$JAR2" "kc_idp_hint=google&prompt=select_account&max_age=0" "$CUSTOMER_EMAIL"
sleep 2
google_login "$JAR2" "$WEB_EXTRA" "$CUSTOMER_EMAIL"
show
[[ "$(tok .idp)" == google && "$(tok .email)" == "$CUSTOMER_EMAIL" ]] || fail "expected a Google sign-in for the customer"
has_step_up && fail "a Google user who is not on the access list must NOT satisfy HasStepUp"
echo "   customer Google sign-in does not satisfy HasStepUp"

echo "== 7. A deployment: the real job runs again while Keycloak is up; users, credentials and links must survive"
api POST /waooaw/users -d '{"username":"password-user@example.org","email":"password-user@example.org","enabled":true,"emailVerified":true,"credentials":[{"type":"password","value":"Password-proof-only-1!","temporary":false}]}'
api PUT /waooaw -d '{"displayName":"tampered by hand"}'
run_job > "$WORK/job2.log" 2>&1 || { tail -40 "$WORK/job2.log"; fail "second migration job failed"; }
grep -q "User $FOUNDER_EMAIL already exists; the existing user and its credentials are kept" "$WORK/job2.log" || fail "the Founder user must be kept, not replaced"
grep -q "Realm 'waooaw' imported" "$WORK/job2.log" || fail "no 'Realm imported' line in the second job log"
start_server
[[ "$(api GET /waooaw | jq -r .displayName)" == "WAOOAW Platform" ]] || fail "the import must still re-apply the realm settings"
[[ "$(user_by_email "$FOUNDER_EMAIL" | jq -r '.[0].id')" == "$FOUNDER_ID" ]] || fail "the Founder user did not survive the import"
[[ "$(api GET "/waooaw/users/$FOUNDER_ID/federated-identity" | jq -r '.[0].identityProvider')" == google ]] || fail "the Founder's Google link did not survive"
[[ "$(user_by_email "$CUSTOMER_EMAIL" | jq length)" == 1 ]] || fail "the customer's Google user did not survive"
PWD_USER="$(user_by_email password-user@example.org | jq -r '.[0].id')"
[[ "$(api GET "/waooaw/users/$PWD_USER/credentials" | jq -r '.[0].type')" == password ]] || fail "a password credential did not survive"
use_google_standin
JAR3="$WORK/after.jar"
google_login "$JAR3" "$WEB_EXTRA" "$FOUNDER_EMAIL"
[[ "$(tok .sub)" == "$FOUNDER_ID" ]] && has_step_up || fail "after the import the Founder cannot step up: $(show)"
echo "   after the second import: users, credentials and the Google link are intact; the Founder still steps up with the same subject"

echo "== 8. An import that cannot be applied stops before it changes anything"
api POST /waooaw/clients -d '{"clientId":"gone-client","publicClient":true}'
GONE="$(api GET '/waooaw/clients?clientId=gone-client' | jq -r '.[0].id')"
api POST "/waooaw/clients/$GONE/roles" -d '{"name":"gone-role"}'
api POST "/waooaw/users/$PWD_USER/role-mappings/clients/$GONE" -d "$(api GET "/waooaw/clients/$GONE/roles/gone-role" | jq -c '[.]')"
if run_job > "$WORK/job3.log" 2>&1; then fail "a job that cannot import must fail"; fi
grep -q 'nothing was changed' "$WORK/job3.log" || { tail -20 "$WORK/job3.log"; fail "the failure must say nothing was changed"; }
[[ "$(api GET '/waooaw/clients?clientId=gone-client' | jq length)" == 1 ]] || fail "the failed job must not have touched the realm"
[[ "$(user_by_email "$FOUNDER_EMAIL" | jq length)" == 1 && "$(user_by_email password-user@example.org | jq length)" == 1 ]] || fail "the failed job must not have touched users"
echo "   the failed job left the realm and every user as they were"
api DELETE "/waooaw/clients/$GONE"
run_job > "$WORK/job4.log" 2>&1 || { tail -40 "$WORK/job4.log"; fail "job failed after the stale client was removed"; }
echo "   and runs again once the stale client is gone"

echo "== 9. Demo database reset: the Founder user is provisioned again with the same identity"
docker rm -f "$KCS" >/dev/null
reset_database
run_job > "$WORK/job5.log" 2>&1 || { tail -40 "$WORK/job5.log"; fail "job after a database reset failed"; }
grep -q "User $FOUNDER_EMAIL will be created" "$WORK/job5.log" || fail "the Founder user must be provisioned after a reset"
start_server
use_google_standin
google_login "$WORK/reset.jar" "kc_idp_hint=google&prompt=select_account&max_age=0" "$FOUNDER_EMAIL"
[[ "$(tok .sub)" == "$FOUNDER_ID" ]] || fail "after a reset the Founder's subject changed: $(show)"
sleep 2
google_login "$WORK/reset.jar" "$WEB_EXTRA" "$FOUNDER_EMAIL"
has_step_up || fail "after a reset the Founder cannot step up: $(show)"
echo "   after a reset the Founder signs in with Google alone, keeps the same subject and steps up"

echo "== 10. Control: the import this replaces (kc.sh import --file ... --override true) really does delete the users"
docker rm -f "$KCS" >/dev/null
printf '{"realm":"waooaw","enabled":true}' > "$WORK/legacy-realm.json"
chmod a+r "$WORK/legacy-realm.json"
docker run --rm --network "$NET" "${KC_ENV[@]}" -v "$WORK/legacy-realm.json:/legacy-realm.json:ro" "$KC_IMAGE" import --file /legacy-realm.json --override true >/dev/null 2>&1 \
  || fail "the legacy-style import did not run"
start_server
[[ "$(user_by_email "$FOUNDER_EMAIL" | jq length)" == 0 ]] || fail "control failed: the legacy-style import was expected to remove the Founder user"
echo "   confirmed: the old import removed the Founder user, which is what the proof above would have caught"

echo
echo "PASS: Google-only Founder sign-in, Google step-up and a user-preserving import proven on $KC_IMAGE with $PG_IMAGE"
echo "NOT PROVEN HERE: Google's own account chooser and its handling of prompt=select_account; whether a Google account used 2-step verification."
