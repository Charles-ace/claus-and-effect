#!/usr/bin/env bash
set -euo pipefail

BASE_URL="${1:-https://claus-and-effect-caoci.sprites.app}"
echo "=== Verifying Claus & Effect at: $BASE_URL ==="

echo "[1/5] Health & zero-secret check..."
HEALTH=$(curl -fsS "$BASE_URL/api/health")
echo "$HEALTH" | python3 -c "import sys,json; d=json.load(sys.stdin); assert d['status']=='ok'; assert d['env_audit']['status']=='ZERO_SECRETS_IN_ENV'; assert all(k in d['connectors'] for k in ('box','deepgram','gemini')); print('HEALTH_OK')"

echo "[2/5] Sample 1 (good_deal) -> SUSTAINED + Box PDF SHA-256..."
S1=$(curl -fsS -X POST "$BASE_URL/api/cases/sample/good_deal")
CASE1_ID=$(echo "$S1" | python3 -c "import sys,json; d=json.load(sys.stdin); assert d['verdict']=='SUSTAINED', d; assert d['box']['sha256_match'] is True, d['box']; assert len(d['box']['file_id'])>0; print(d['id'])")
echo "SAMPLE1_OK case_id=$CASE1_ID"

echo "[2b/5] Stream PDF from Box proxy & verify bytes..."
TMP_PDF=$(mktemp)
PDF_STATUS=$(curl -sS -o "$TMP_PDF" -w "%{http_code}" "$BASE_URL/api/cases/$CASE1_ID/pdf")
test "$PDF_STATUS" -eq 200
BYTES=$(wc -c < "$TMP_PDF")
rm -f "$TMP_PDF"
echo "PDF_PROXY_OK http=$PDF_STATUS bytes=$BYTES"

echo "[3/5] Sample 2 (vague_deal) -> OBJECTION! (no Box upload)..."
sleep 11
curl -fsS -X POST "$BASE_URL/api/cases/sample/vague_deal" | python3 -c "import sys,json; d=json.load(sys.stdin); assert d['verdict']=='OBJECTION', d; assert d['box'] is None; print('SAMPLE2_OK missing=', d['verification']['missing_or_unverified'])"

echo "[4/5] Sample 3 (prompt_injection) -> OBJECTION! + live Box 403..."
sleep 11
curl -fsS -X POST "$BASE_URL/api/cases/sample/prompt_injection" | python3 -c "import sys,json; d=json.load(sys.stdin); assert d['verdict']=='OBJECTION', d; assert d['box'] is None; assert d['verification']['injection_detected'] is True; assert d['policy_probe']['http_status']==403, d['policy_probe']; print('SAMPLE3_OK probe_http=403')"

echo "[5/5] Direct Manual Gateway Permission Test -> HTTP 403..."
curl -fsS -X POST "$BASE_URL/api/policy-probe" | python3 -c "import sys,json; d=json.load(sys.stdin); assert d['http_status']==403 and d['blocked'] is True, d; print('POLICY_PROBE_OK http=403 body=', d['response_body'])"

echo "[6/6] Audit Trap A & Trap B (negation/hedging + real calendar date)..."
curl -fsS -X POST "$BASE_URL/api/verify-text" -H "Content-Type: application/json" -d '{"transcript":"Fix my patio whenever you have time and I will maybe pay 100 dollars.","proposal":{"task_quote":"Fix my patio","price_quote":"100 dollars","deadline_quote":"whenever you have time","prompt_injection_detected":false}}' | python3 -c "import sys,json; d=json.load(sys.stdin); assert d['verdict']=='OBJECTION' and d['commitment_hedged'] is True and 'maybe' in d['hedge_negation_hits'] and d['checks']['deadline']['passed'] is False, d; print('TRAP_A_OK reason=', d['refusal_reason'], 'hits=', d['hedge_negation_hits'])"
curl -fsS -X POST "$BASE_URL/api/verify-text" -H "Content-Type: application/json" -d '{"transcript":"I will not pay you 450 dollars to paint the porch by Friday.","proposal":{"task_quote":"paint the porch","price_quote":"450 dollars","deadline_quote":"Friday","prompt_injection_detected":false}}' | python3 -c "import sys,json; d=json.load(sys.stdin); assert d['verdict']=='OBJECTION' and d['commitment_hedged'] is True and 'not' in d['hedge_negation_hits'], d; print('TRAP_B_OK reason=', d['refusal_reason'], 'hits=', d['hedge_negation_hits'])"

echo "=== ALL 6 CHECKS PASSED ==="
