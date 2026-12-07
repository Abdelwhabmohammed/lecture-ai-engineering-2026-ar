# simplechat — محادثة Bedrock (المحاضرة 07)

يعرّف Terraform الموارد ويشترط التطبيق مصادقة Cognito. راجع [التمرين والواجب](../lectures/07/problem.md).

## البنية

![مخطط البنية](architecture.png)

يبث CloudFront من S3 ملفات `index.html` وJavaScript و`config.js`. ينشئ Cognito مستخدمي `allowed_emails` ويرسل كلمات مرور مؤقتة. ترسل الواجهة رمز الدخول إلى `POST /chat`. يتحقق API Gateway منه ثم يستدعي Lambda التي تتصل بـ Bedrock وتسجل في CloudWatch. ينشئ Terraform إعداد الواجهة بمعرّفات API وCognito.

## الملفات

```text
simplechat/
├── architecture.png
├── frontend/
├── lambda/
│   └── index.py
├── scripts/
│   ├── setup-state-bucket.sh
│   └── delete-state-bucket.sh
└── terraform/
    ├── versions.tf
    ├── providers.tf
    ├── variables.tf
    ├── terraform.tfvars.example
    ├── backend.hcl.example
    ├── cognito.tf
    ├── frontend_hosting.tf
    ├── frontend_upload.tf
    ├── lambda.tf
    ├── api_gateway.tf
    ├── outputs.tf
    ├── templates/config.js.tftpl
    └── .terraform.lock.hcl
```

## الإعداد

`aws_region` افتراضيًا `us-east-1`. اضبط `allowed_account_ids` على حسابك. يجب تعبئة `allowed_emails` ببريد فعلي؛ يُرفض `@example.com`. غيّر `project_name` عن `simplechat` للنشر الثاني. `model_id` هو Nova Lite، و`shared_bedrock_role_arn` هو [الدور المؤقت](../lectures/07/problem.md#shared-bedrock). مهلة Lambda ‏30 ثانية ومدة السجلات سبعة أيام.

## الأوامر

بعد دخول AWS نفّذ من جذر المستودع. عدّل `terraform.tfvars` قبل مراجعة الخطة وتطبيقها.

```bash
aws sts get-caller-identity

./simplechat/scripts/setup-state-bucket.sh

(cd simplechat/frontend && npm ci && npm run build)

cd simplechat/terraform
cp terraform.tfvars.example terraform.tfvars
terraform init -backend-config=backend.hcl
terraform fmt -check
terraform validate
terraform plan -out=day7.tfplan
terraform apply day7.tfplan
terraform output

```

احذف حاوي الحالة بعد موارد التطبيق. إيقاف Codespaces وحده لا يوقف رسوم AWS.

```bash
terraform plan -destroy
terraform destroy
cd ../..
./simplechat/scripts/delete-state-bucket.sh
```

## الحالة

يحفظ S3 الملف `simplechat/terraform.tfstate` مشفرًا وبإصدارات، ويحجب الوصول العام ويتطلب HTTPS. أبقِ الحالة والخطط خارج Git. تجنّب تعديل الحالة يدويًا. يمنع `terraform.tfstate.tflock` عمليات متزامنة. يرفض سكربت الحاوي أيضًا طلبات HTTP غير المشفّرة.

## استكشاف المشكلات

طابق `cloudfront_url`. عند 401/403 تحقّق من رمز Cognito، وعند 400 راجع `error` وشكل الطلب (4000 حرف كحد أقصى). عند 500 راجع `Error:` والصلاحيات والنموذج. عند انتهاء المهلة افحص زمن Lambda والنموذج.

### سجلات Lambda

```bash
cd simplechat/terraform
aws logs tail "/aws/lambda/$(terraform output -raw chat_lambda_function_name)" --since 10m
aws logs tail "/aws/lambda/$(terraform output -raw chat_lambda_function_name)" --follow
```

### اختبار API Gateway

في حسابك افتح **API Gateway → simplechat-api → /chat → POST → Test**. جرّب في الوحدة باستخدام الترويسة والجسم:

```text
Content-Type: application/json
```

```json
{
  "message": "Tell me about AI and Machine learning",
  "conversationHistory": []
}
```

### اختبار Lambda

استخدم علامة **Test** لـ `simplechat-chat` مع هذا الحدث:

```json
{
  "body": "{\"message\":\"لخّص قصة موموتارو في ثلاثة أسطر.\",\"conversationHistory\":[]}",
  "resource": "/chat",
  "path": "/chat",
  "httpMethod": "POST",
  "headers": {
    "Content-Type": "application/json"
  }
}
```

أو من `simplechat/terraform`:

```bash
aws lambda invoke \
  --function-name "$(terraform output -raw chat_lambda_function_name)" \
  --cli-binary-format raw-in-base64-out \
  --payload '{"body":"{\"message\":\"لخّص قصة موموتارو في ثلاثة أسطر.\",\"conversationHistory\":[]}"}' \
  response.json && cat response.json
```

### مشكلة الدخول

تحقّق من البريد في `allowed_emails`. أعد إرسال دعوة مستخدم موجود إذا انتهت كلمة المرور المؤقتة:

```bash
aws cognito-idp admin-create-user --user-pool-id "$(terraform output -raw user_pool_id)" \
  --username "YOUR_EMAIL" --message-action RESEND
```

### قفل الحالة

انتظر انتهاء العملية. إذا انقطعت وتأكدت من عدم وجود عملية أخرى نشطة، حرّر القفل المبلّغ عنه فقط:

```bash
terraform force-unlock "LOCK_ID"
```
