#!/usr/bin/env bash
# ------------------------------------------------------------
# Terraform の state を保存した S3 バケットを削除する（演習の最後の片付け）。
#
# 使い方（リポジトリのルートで実行）:
#   ./scripts/delete-state-bucket.sh
#
# - 先に terraform destroy を済ませておくこと。
#   state に管理中のリソースが残っている場合は、削除せずに終了する。
# - バケット内のすべての版（バージョン）を削除するため、元に戻せない。
# ------------------------------------------------------------
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TF_DIR="${SCRIPT_DIR}/../terraform"

REGION="${AWS_REGION:-us-east-1}"
ACCOUNT_ID="$(aws sts get-caller-identity --query Account --output text)"
BUCKET="${STATE_BUCKET:-simplechat-tfstate-${ACCOUNT_ID}-${REGION}}"

echo "حساب AWS : ${ACCOUNT_ID}"
echo "حاوي الحالة : ${BUCKET}"
echo

if ! aws s3api head-bucket --bucket "${BUCKET}" --expected-bucket-owner "${ACCOUNT_ID}" >/dev/null 2>&1; then
  echo "لم يتم العثور على الحاوي. لا يوجد شيء لحذفه."
  exit 0
fi

# state に管理中のリソースが残っていないか確認する
if [ -z "${SKIP_STATE_CHECK:-}" ]; then
  REMAINING="$(terraform -chdir="${TF_DIR}" state list 2>/dev/null || echo "__ERROR__")"
  if [ "${REMAINING}" = "__ERROR__" ]; then
    echo "تعذّر تنفيذ terraform state list."
    echo "نفّذ terraform init -backend-config=backend.hcl في مجلد terraform ثم أعد المحاولة."
    exit 1
  fi
  if [ -n "${REMAINING}" ]; then
    echo "ما زالت الحالة تحتوي على موارد. نفّذ terraform destroy أولًا:"
    echo "${REMAINING}"
    exit 1
  fi
  echo "الحالة خالية من الموارد المُدارة."
fi

read -r -p "أدخل اسم الحاوي لحذفه: " ANSWER
if [ "${ANSWER}" != "${BUCKET}" ]; then
  echo "أُلغيت العملية لعدم تطابق الاسم."
  exit 1
fi

# すべての版と削除マーカーを消してから、バケットを削除する
for KIND in Versions DeleteMarkers; do
  while :; do
    COUNT="$(aws s3api list-object-versions --bucket "${BUCKET}" --max-items 500 \
      --query "length(${KIND} || \`[]\`)" --output text)"
    [ "${COUNT}" = "0" ] && break
    aws s3api delete-objects --bucket "${BUCKET}" --delete "$(aws s3api list-object-versions \
      --bucket "${BUCKET}" --max-items 500 \
      --query "{Objects: ${KIND}[].{Key: Key, VersionId: VersionId}, Quiet: \`true\`}" --output json)" >/dev/null
    echo "${KIND}: حُذف ${COUNT} من العناصر."
  done
done

aws s3api delete-bucket --bucket "${BUCKET}" --region "${REGION}"
rm -f "${TF_DIR}/backend.hcl"
echo "حُذف الحاوي ${BUCKET}."
