# المحاضرة 07 — تمرين وواجب نشر تطبيق محادثة على AWS

## الأهداف

انشر تطبيق محادثة يستخدم Amazon Bedrock في حساب AWS الذي خصّصته لك الدورة. افحص الخطة للتحقق من الحساب والموارد والصلاحيات قبل التطبيق. اختبر الدخول والرد والسجلات، وقدّر التكلفة الشهرية، ثم جرّب التعديل وإعادة النشر والتنظيف.

استخدم GitHub Codespaces في نسختك المتفرعة. سجّل الدخول إلى الحساب المخصّص بالأمر `aws sso login`. يستخدم التمرين Bedrock، ويمكنك استخدام مفتاح Gemini من المحاضرة 01 في المستوى المتقدم 1.

## التطبيق والملفات

يتطلّب [simplechat](../../simplechat/) تسجيل الدخول. راجع [مخطط البنية](../../simplechat/architecture.png) و[README](../../simplechat/README.md).

| الوظيفة | الخدمة | ملف التعريف |
|---|---|---|
| توزيع الواجهة | CloudFront | `frontend_hosting.tf` |
| تخزين الملفات | S3 | `frontend_hosting.tf` و`frontend_upload.tf` |
| المصادقة | Cognito | `cognito.tf` |
| مدخل API | API Gateway | `api_gateway.tf` |
| المعالجة | Lambda (Python) | `lambda.tf` و`simplechat/lambda/index.py` |
| الردود | Bedrock (Amazon Nova Lite) | النموذج والصلاحيات في `lambda.tf` |
| السجلات | CloudWatch Logs | `lambda.tf` |

توجد التعريفات في [مجلد Terraform](../../simplechat/terraform/). الملف الذي تعدّله في التمرين هو `terraform.tfvars` المنسوخ من [ملف المثال](../../simplechat/terraform/terraform.tfvars.example). في STEP 2 شغّل [سكربت إعداد مخزن الحالة](../../simplechat/scripts/setup-state-bucket.sh) وابنِ [واجهة React](../../simplechat/frontend/) باستخدام Vite. في التنظيف استخدم [سكربت الحذف](../../simplechat/scripts/delete-state-bucket.sh).

## التكلفة والتنظيف

تبقى موارد AWS قابلة للفوترة بعد إيقاف Codespaces أو حذفه. سلّم التمرين والواجب ثم [نظّف الموارد](#cleanup) عند انتهاء الحاجة إليها. إذا واصلت بعد الموعد، سجّل موعد التنظيف المخطّط في `answer.md` وحدّثه عند الانتهاء. تتيح لك الحالة المخزنة في S3 [المتابعة من Codespace جديد](#new-codespace).

## التمرين (30 دقيقة)

يستغرق التحضير والخطوات حتى STEP 6 نحو 26 دقيقة. يمكنك التجهيز قبل المحاضرة.

### التحضير — إنشاء lec07 وإعادة بناء الحاوية (5 دقائق)

1. اختر **Sync fork → Update branch** في صفحة نسختك على GitHub إذا توفر تحديث.
2. شغّل التالي في الطرفية:

```bash
git switch main
git pull --no-rebase
git switch -c lec07
```

3. شغّل **Codespaces: Rebuild Container** من شريط البحث واضغط **Rebuild**. تستغرق العملية بضع دقائق وتحفظ ملفاتك.
4. بعد إعادة الاتصال، تحقّق من الفرع والإصدارات:

```bash
git branch --show-current
terraform version
aws --version
node --version
```

استخدم `git switch lec07` إذا كان الفرع موجودًا أو ظهر `main`. إذا لم تجد Terraform فأعد بناء الحاوية أو أنشئ Codespace جديدًا. احفظ العمل السابق في commit قبل تبديل الفرع. عند التعارض بعد pull استخدم `git merge --abort` واتبع الطريقة أدناه.

#### إذا كان العمل السابق غير مكتمل

ابدأ من وسم النسخة المترجمة `lec07-start` وأعد بناء الحاوية كما في التحضير. استخدم الطريقة نفسها عند تعارض Sync fork وتجنّب **Discard commits** حتى تحتفظ بعملك. يحدّث `-f` نسخة الوسم المحلية.

```bash
git fetch -f https://github.com/matsuolab/lecture-ai-engineering-2026-ar.git tag lec07-start
git switch -c lec07 lec07-start
```

### STEP 1 — تسجيل الدخول والتحقق من حساب AWS (3 دقائق)

في أول استخدام هيّئ الملف الشخصي بواسطة رمز الجهاز:

```bash
aws configure sso --use-device-code
```

| السؤال | القيمة |
|---|---|
| SSO session name | `aie-sso` |
| SSO start URL | `https://d-9567b5c296.awsapps.com/start` |
| SSO region | `ap-northeast-1` |
| SSO registration scopes | اضغط Enter لاستخدام `sso:account:access` |
| Default client Region | `us-east-1` |
| CLI default output format | `json` |
| Profile name | `lecture-practical-ai-engineering` |

افتح العنوان الذي يظهر وأذِن بالرمز للمتابعة. تختار CLI الحساب والدور الوحيد `Student` تلقائيًا. تسجيل الدخول في طوكيو والتطبيق في فرجينيا الشمالية. عند تسجيل الدخول مرة أخرى أو عند انتهاء صلاحيته:

```bash
aws sso login --use-device-code --profile lecture-practical-ai-engineering
```

اضبط الملف الشخصي في كل طرفية جديدة:

```bash
export AWS_PROFILE=lecture-practical-ai-engineering
aws sts get-caller-identity
```

طابق `Account` مع حسابك المخصّص، وتحقّق من `AWSReservedSSO_Student_` داخل `Arn`. يحتوي ARN بريدك، فامتنع عن لصق النتيجة في التسليم أو المحادثة. اختبر Bedrock:

```bash
aws bedrock-runtime converse \
  --model-id us.amazon.nova-lite-v1:0 \
  --messages '[{"role":"user","content":[{"text":"Hello"}]}]' \
  --query 'output.message.content[0].text' --output text
```

ظهور رد نصّي يعني النجاح. عند `AccessDeniedException` أثناء فحص الحساب أو `ThrottlingException` بسبب حد الرموز اليومي، واصل STEP 2. راجع [Bedrock المشترك](#shared-bedrock).

### STEP 2 — إعداد تخزين الحالة وبناء الواجهة (3 دقائق)

شغّل السكربت من جذر المستودع. تأكّد من الحساب وتحقّق من `terraform/backend.hcl` الناتج.

```bash
./simplechat/scripts/setup-state-bucket.sh
```

```bash
cd simplechat/frontend
npm ci
npm run build
cd ../terraform
```

يستخدم الحاوي `simplechat-tfstate-<account-id>-<region>` التشفير وإصدارات الملفات ويحجب الوصول العام. يعيد السكربت استخدام الحاوي الموجود. بقاء الحالة في S3 يتيح إدارة الموارد وحذفها بعد حذف Codespace. يتجاهل Git ملف `backend.hcl` الذي يحتوي معرّف الحساب. توجد نتيجة البناء في `simplechat/frontend/build/`.

### STEP 3 — مراجعة الخطة (3 دقائق)

انسخ المثال في `simplechat/terraform`:

```bash
cp terraform.tfvars.example terraform.tfvars
```

أزل علامة التعليق من `allowed_account_ids` وضع حسابك حتى يرفض Terraform الحساب الخطأ. استبدل `you@example.com` في `allowed_emails` ببريدك. لا يمكن الدخول إلا للعناوين المسجّلة. إنشاء حساب من الواجهة معطّل.

```hcl
allowed_account_ids = ["123456789012"]
allowed_emails      = ["your-name@example.ac.jp"]
```

هيّئ خلفية S3 وثبّت مزوّد Terraform المقيد بملف القفل. لا يطبع `fmt -check` شيئًا إذا كان التنسيق صحيحًا. تحقّق من الصياغة واحفظ الخطة:

```bash
terraform init -backend-config=backend.hcl
terraform fmt -check
terraform validate
terraform plan -out=day7.tfplan
```

مع بريد واحد توقّع `Plan: 36 to add, 0 to change, 0 to destroy.`. يضيف كل بريد موردًا. افحص CloudFront ومجموعة Cognito ومستخدمها ووظيفة Lambda. تحقّق من `bedrock:InvokeModel` و`bedrock:InvokeModelWithResponseStream` و`sts:AssumeRole` الخاص [بالدور المشترك](#shared-bedrock) في `aws_iam_role_policy.chat_lambda_bedrock`. توقّف إذا ظهر حذف أو استبدال أو صلاحية أوسع أو حساب غير متوقّع.

5. اعرض الخطة المحفوظة بعد إخفاء معرّفات الحساب والبريد:

```bash
terraform show -no-color day7.tfplan | sed -E 's/[0-9]{12}/<ACCOUNT_ID>/g; s/[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+/<EMAIL>/g'
```

استخدم المخرجات المنقّحة لكل مقتطف في التمرين والواجب؛ فقد تعرض المخرجات الأصلية معرّفات وعناوين بريد. افحص الإخفاء قبل اللصق. في التمرين الصق الجزء من `# aws_lambda_function.chat will be created` حتى قوسه الأخير فقط. راجع الاسم وبيئة التشغيل و`MODEL_ID` و`SHARED_BEDROCK_ROLE_ARN` ومهلة التنفيذ.

### STEP 4 — تطبيق الخطة والحصول على العنوان (5 دقائق)

```bash
terraform apply day7.tfplan
terraform output
```

مع مستخدم واحد توقّع `Apply complete! Resources: 36 added, 0 changed, 0 destroyed.`. يستغرق CloudFront نحو 3–5 دقائق. تصل الدعوات بالبريد. سجّل السطر الأخير و`cloudfront_distribution_id`. افتح `cloudfront_url` بنفسك وأبقِه خارج التسليم.

```text
api_gateway_url = "https://xxxxxxxxxx.execute-api.us-east-1.amazonaws.com/prod/"
aws_account_id = "123456789012"
aws_region = "us-east-1"
chat_api_endpoint = "https://xxxxxxxxxx.execute-api.us-east-1.amazonaws.com/prod/chat"
chat_lambda_function_name = "simplechat-chat"
cloudfront_distribution_id = "EXXXXXXXXXXXXX"
cloudfront_url = "https://dxxxxxxxxxxxxx.cloudfront.net"
model_id = "us.amazon.nova-lite-v1:0"
user_pool_client_id = "xxxxxxxxxxxxxxxxxxxxxxxxxx"
user_pool_id = "us-east-1_xxxxxxxxx"
website_bucket_name = "simplechat-web-xxxxxxxxxxxxxxxxxxxxxxxxxx"
```

تطبيق ملف الخطة يطبّق التغييرات التي راجعتها. إذا تغيّرت الحالة بعد حفظه يعطي Terraform رسالة `Saved plan is stale`.

### STEP 5 — اختبار الدخول والرد والسجلات (5 دقائق)

1. افتح `cloudfront_url` وابحث عن رسالة **simplechat: temporary password**.
2. أدخل البريد وكلمة المرور المؤقتة في **Email** و**Password** واضغط **Sign in**. أكّد كلمة مرور جديدة من 8 أحرف على الأقل تشمل أحرفًا كبيرة وصغيرة وأرقامًا.
3. أرسل سؤالًا قصيرًا وتحقّق من الرد.
4. جرّب API دون تسجيل الدخول. توقّع 401 من أداة التحقق Cognito في API Gateway. لا تُستدعى Lambda في هذه الحالة.

```bash
curl -i -X POST "$(terraform output -raw chat_api_endpoint)" \
  -H 'Content-Type: application/json' \
  -d '{"message":"hello","conversationHistory":[]}'
```

افتح سجلات Lambda للسؤال بعد دخولك:

```bash
aws logs tail "/aws/lambda/$(terraform output -raw chat_lambda_function_name)" --since 10m \
  --filter-pattern '?"Using model" ?"Bedrock response" ?REPORT'
```

الصق الأسطر المعروضة فقط. يحدّد `Using model:` النموذج، ويعرض `Bedrock response:` حقول `usage` لرموز الإدخال والإخراج، ويعرض `REPORT` الزمن والذاكرة. راجع البريد المزعج عند غياب الدعوة. تنتهي كلمة المرور المؤقتة بعد سبعة أيام. راجع [استكشاف المشكلات](#troubleshooting) لإعادة الإرسال. الواجهة لا تعرض **Create Account**.

### STEP 6 — تسجيل النتائج وتسليمها (دقيقتان)

املأ [answer.md](answer.md) بنتائج STEP 3–5. افحص `git status` للتأكد من أن هذا هو الملف الوحيد الذي تغيّر. يتجاهل Git ملفي `terraform.tfvars` و`backend.hcl`.

```bash
cd ../..
git status
git add lectures/07/answer.md
git commit -m "تمرين المحاضرة 07"
git push -u origin lec07
```

افتح PR من `lec07` إلى `main` داخل نسختك. سلّم ما أكملت إذا لم تنه التمرين، وادفع المتابعة إلى الفرع نفسه. أبقِ الموارد للـ[واجب](#homework).

<a id="cleanup"></a>

### التنظيف

بعد التسليم وانتهاء الحاجة إلى AWS، احذف التطبيق والحالة. للبدء مجددًا ارجع إلى STEP 2. سجّل نتيجة التنظيف وادفعها. لتأجيله، اكتب الموعد وأبقِ عنوان التطبيق خاصًا؛ تستمر الرسوم حتى التنظيف.

اقرأ خطة الحذف قبل تأكيدها بكتابة `yes`. قد يستغرق حذف CloudFront من 3 إلى 10 دقائق.

```bash
cd simplechat/terraform
terraform plan -destroy
terraform destroy
```

بعد `Destroy complete!` (36 موردًا في تمرين البريد الواحد)، احذف حاوي الحالة. يطلب السكربت الاسم الدقيق ويتوقف إذا كانت هناك موارد باقية في الحالة.

```bash
cd ../..
./simplechat/scripts/delete-state-bucket.sh
```

تحقّق في وحدة AWS من إزالة مواردك في S3 وCloudFront وLambda وAPI Gateway وCognito وCloudWatch Logs. إن أنشأت سر Gemini، احذفه أيضًا وفق [الخطوة 4](#gemini). اختر **Stop Current Codespace**.

<a id="new-codespace"></a>

### المتابعة من Codespace جديد

الحالة باقية في S3. هيّئ SSO إن لزم ثم شغّل من جذر المستودع:

```bash
aws sso login --use-device-code --profile lecture-practical-ai-engineering
export AWS_PROFILE=lecture-practical-ai-engineering
aws sts get-caller-identity
./simplechat/scripts/setup-state-bucket.sh
cd simplechat/frontend && npm ci && npm run build && cd ../terraform
cp terraform.tfvars.example terraform.tfvars
terraform init -backend-config=backend.hcl
terraform plan
```

أعد كتابة الحساب والبريد والنموذج في `terraform.tfvars`. أعد إعداد الخطة بعدها. عند تطابق القيم يفترض ظهور `No changes.`.

<a id="shared-bedrock"></a>

### Bedrock المشترك

حل مؤقت للمحاضرة 07، ينتهي دوره بعد موعد الواجب. تجرّب Lambda حسابك أولًا. لا ينتقل إلى `shared_bedrock_role_arn` إلا عند خطأ التحقق من الحساب `AccessDeniedException` أو انعدام الحصة اليومية `ThrottlingException`. تستمر النسخة العاملة في استخدامه. أضف `?Switching` إلى مرشح السجل لرؤية الانتقال.

الدور المشترك مخصص لنماذج Amazon Nova مثل `us.amazon.nova-lite-v1:0` و`us.amazon.nova-micro-v1:0`. قد ينتج 500 عند استخدام نموذج آخر أو انتهاء الدور. الحصة مشتركة؛ عند 429 في السجلات انتظر وجرّب مرة أخرى. المشاريع اللاحقة تحتاج حسابًا صالحًا خاصًا بك.

<a id="troubleshooting"></a>

### استكشاف المشكلات

في طلب المساعدة أخفِ معرّفات الحساب والبريد والرموز وكلمات المرور.

| المشكلة | الإجراء |
|---|---|
| Terraform غير موجود | أعد بناء الحاوية |
| انتهى SSO أو لا توجد بيانات اعتماد | أعد الدخول واضبط `AWS_PROFILE` |
| AWS account ID not allowed | طابق حساب STS مع `allowed_account_ids` |
| Backend initialization required | أنشئ `backend.hcl` في STEP 2 ثم نفّذ init |
| غياب `frontend/build/index.html` | ابنِ الواجهة |
| قفل الحالة | انتظر انتهاء عملية Terraform الأخرى |
| دعوة غائبة أو منتهية | راجع البريد المزعج، ثم استخدم Cognito `admin-create-user` مع `--message-action RESEND` كما في README |
| Incorrect username or password | تحقّق من كلمة المرور والبريد والقائمة. أعد plan وapply بعد التعديل |
| 500 | افحص `Error:` في Lambda ثم المعرّف والصلاحيات والحصة |
| حذف أو استبدال غير متوقع | توقّف قبل apply وراجع `git diff` |

راجع [README للتطبيق](../../simplechat/README.md) لاختبار API Gateway وLambda منفصلين.

<a id="homework"></a>

## الواجب — نفّذ المستويات بالترتيب

ابدأ بـ**الأساسي ثم التطبيقي ثم المتقدم 1 ثم المتقدم 2** وسلّم ما أنجزت. وثّق تغييرات التطبيقي والمتقدم 1 وأعدها قبل متابعة المستوى التالي. يبدأ المتقدم 2 من الحالة الأساسية. بعد انتهاء حاجتك إلى AWS نفّذ [التنظيف](#cleanup).

### الأساسي

أكمل STEP 5 وسجّل وقت السجل والنموذج والرموز والمدة. وضّح من يمكنه رؤية الصفحة واستدعاء API والتسجيل، وما يحتاج تسجيل الدخول. اربط أدوار البنية بنتائج `terraform state list`. افترض مثلًا 100 مستخدم × 10 أسئلة × 20 يومًا = 20,000 سؤال. استخدم `usage` و[سعر Bedrock](https://aws.amazon.com/bedrock/pricing/) لحساب الأسئلة × (رموز الإدخال × سعرها + رموز الإخراج × سعرها). يزداد الإدخال مع سجل المحادثة. أضف تكاليف التنفيذ والتخزين والاتصال قبل خصم الحصة المجانية.

### التطبيقي

نفّذ تغييرًا واحدًا وأعد السؤال نفسه. تغيير `model_id` إلى Nova Micro يحدّث `MODEL_ID`، وتغيير `maxTokens` أو `temperature` في `index.py` يغيّر `source_code_hash`، ونص الواجهة يتطلب بناءً جديدًا يبدّل أسماء الملفات ويحدّث `index.html`. توقّف عند استبدال الحاوي أو التوزيع. تحقّق من السعر والصلاحيات وشكل الطلب عند تبديل النموذج.

```bash
cd simplechat/terraform
terraform plan -out=day7.tfplan
terraform apply day7.tfplan
```

سجّل السبب والخطة المنقّحة والنتائج وطريقة الرجوع. راجع `git diff` وأعد الملفات المعنية. أعد `terraform.tfvars` يدويًا. راجع الخطة وأعد التطبيق قبل المتقدم 1.

### المتقدم 1 — تبديل واجهة النموذج

عدّل `invoke_bedrock(...)` في `simplechat/lambda/index.py`. جرّب طلبًا مختصرًا قبل تعديل الشيفرة وإعادة النشر. يمكنك استخدام Gemini باستخدام `GEMINI_API_KEY` أو مزوّد آخر أو Ollama محليًا عبر وصول موثّق مثل ngrok. راجع المصادقة والتكلفة والحدود والموارد وإيقاف الخدمة. شخّص URL وHTTPS (404)، المصادقة (401/403)، JSON (400/422)، شكل الرد، الحصة (429)، والمهلة (Lambda ‏30 ثانية وAPI Gateway ‏29 ثانية).

<a id="gemini"></a>

#### الاتصال بـ Gemini

1. أرسل طلبًا تجريبيًا:

```bash
curl -s "https://generativelanguage.googleapis.com/v1beta/models/gemini-3.5-flash-lite:generateContent" \
  -H "x-goog-api-key: $GEMINI_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"contents":[{"role":"user","parts":[{"text":"لخّص قصة موموتارو في ثلاثة أسطر."}]}]}'
```

النص في `candidates[0].content.parts[0].text` والرموز في `usageMetadata`.
2. استخدم `generateContent` و`x-goog-api-key`. حوّل `messages` إلى `contents` و`content` إلى `parts` و`assistant` إلى `model` في الطلب إلى Gemini فقط. احتفظ بعقد `conversationHistory` مع الواجهة. استخدم `generationConfig/maxOutputTokens` وطابق حقول النص والرموز. يمكنك استخدام `urllib.request`؛ احزم أي مكتبة خارجية مع Lambda. حدّد `model_id = "gemini-3.5-flash-lite"` لـ `MODEL_ID`.
3. خزّن المفتاح خارج Terraform؛ فالمتغيرات و`aws_secretsmanager_secret_version` تترك القيمة صريحة في الحالة حتى مع `sensitive = true`.

```bash
aws secretsmanager create-secret --name simplechat/gemini-api-key --secret-string "$GEMINI_API_KEY"
```

اقرأ البيانات الوصفية فقط بـ `data "aws_secretsmanager_secret"` في `lambda.tf`. امنح `secretsmanager:GetSecretValue` لهذا السر وحده، ومرّر ARN في بيئة Lambda. اقرأ `get_secret_value(SecretId=...)["SecretString"]` باستخدام boto3 واحتفظ بالقيمة في الذاكرة. افحص تغييرات IAM وLambda قبل التطبيق. يمكنك إزالة صلاحيات Bedrock غير المستخدمة.

4. احذف السر بعد [التنظيف](#cleanup). ليس موردًا يديره Terraform، ويكلّف نحو 0.40 دولار شهريًا.

```bash
aws secretsmanager delete-secret --secret-id simplechat/gemini-api-key --force-delete-without-recovery
```

أبقِ المفتاح خارج الشيفرة وGit. يستهلك المستخدمون الآخرون حصتك. قد تستخدم Gemini طلبات الحصة المجانية لتحسين خدماتها، فلا ترسل بيانات شخصية أو سرية. سجّل الأعطال مثل 429 وأساس التصحيح.

<a id="restore-bedrock"></a>

#### استعادة Bedrock قبل المتقدم 2

راجع الفروق وأعد `simplechat/lambda/index.py` و`simplechat/terraform/lambda.tf` وأي ملفات أخرى. استخدم `git restore --source=<commit> <file>` إذا حفظت التغييرات في commit. أعد `model_id = "us.amazon.nova-lite-v1:0"` يدويًا. راجع إزالة صلاحية Secrets Manager وتغييرات Lambda؛ قد يظهر حذف إذا أضفت الصلاحية كمورد مستقل. طبّق واختبر الرد و`Using model:`. سجّل الاستعادة واحذف السر عند التنظيف النهائي.

<a id="blue-green"></a>

### المتقدم 2 — التحويل والرجوع باستخدام Blue/Green

أبقِ Blue أثناء إعداد Green. يمرّر اختبار canary جزءًا من الطلبات إلى Green. تستطيع إصدارات Lambda الثابتة والاسم المستعار `live` تحويل الطلبات دون تغيير الواجهة.

```text
المتصفح → API Gateway → الاسم live ─┬→ الإصدار 1 (Blue) 90%
                                     └→ الإصدار 2 (Green) 10%
```

ابدأ من الحالة الأساسية: لا تعديلات تحت `simplechat/`، مع Nova Lite و`No changes.`. نفّذ 2-1 قبل 2-2. احفظ وراجع `day7.tfplan` ثم طبّق الملف المحفوظ لكل مرحلة. استخدم الخطة المنقّحة للتسليم.

#### 2-1 — تنفيذ التحويل والرجوع

1. أضف `publish = true` إلى `aws_lambda_function.chat` وأنشئ `lambda_alias.tf` وأضف المتغيرات والمخرجات. في `api_gateway.tf` اضبط `uri` على `aws_lambda_alias.live.invoke_arn` وأضف `qualifier = aws_lambda_alias.live.name` إلى `aws_lambda_permission.api_gateway`.

```hcl
resource "aws_lambda_alias" "live" {
  name             = "live"
  function_name    = aws_lambda_function.chat.function_name
  function_version = coalesce(var.stable_version, aws_lambda_function.chat.version)

  # وجّه بعض الطلبات إلى أحدث إصدار عندما تكون canary_weight أكبر من صفر.
  dynamic "routing_config" {
    for_each = var.canary_weight > 0 ? [1] : []
    content {
      additional_version_weights = {
        (aws_lambda_function.chat.version) = var.canary_weight
      }
    }
  }

  lifecycle {
    precondition {
      condition     = var.canary_weight == 0 || (var.stable_version != null && var.stable_version != aws_lambda_function.chat.version)
      error_message = "عندما تكون canary_weight أكبر من صفر، عيّن stable_version إلى إصدار أقدم."
    }
  }
}
```

```hcl
variable "stable_version" {
  description = "الإصدار الرئيسي Blue للاسم live. تحدد null الإصدار الأحدث."
  type        = string
  default     = null
}

variable "canary_weight" {
  description = "نسبة الطلبات الموجهة إلى أحدث إصدار Green، من 0 شاملًا إلى أقل من 1."
  type        = number
  default     = 0

  validation {
    condition     = var.canary_weight >= 0 && var.canary_weight < 1
    error_message = "يجب أن تكون canary_weight أكبر من أو تساوي 0 وأقل من 1."
  }
}

output "chat_lambda_latest_version" {
  value = aws_lambda_function.chat.version
}
```

توقّع 3 إضافات و3 تغييرات وحذفين بسبب الاستبدال. افحص `terraform output chat_lambda_latest_version` وجرب الواجهة. استخدم أرقام إصداراتك الفعلية. إذا ظهر 500 بعد التطبيق فانتظر دقيقة أو دقيقتين.

2. سجّل معايير القبول قبل Green، مثل صفر أخطاء وزمن لا يتجاوز ضعف Blue وردود كاملة. قرّر ماذا تفعل إن كانت العينات أقل من ثلاث.
3. غيّر سطر النموذج الموجود وأضف السطرين. احتفظ بـ `allowed_account_ids`. يؤدي تكرار `model_id` إلى `Attribute redefined`. توقّع تغييرين دون إضافة أو حذف.

```hcl
model_id       = "us.amazon.nova-micro-v1:0" # استبدل السطر الموجود.
stable_version = "1"                         # استخدم رقم الإصدار الذي تحققت منه في الخطوة 1.
canary_weight  = 0.1
```

4. استدعِ الاسم المستعار 30 مرة واحسب `ExecutedVersion`:

```bash
FN=$(terraform output -raw chat_lambda_function_name)
for i in $(seq 1 30); do
  aws lambda invoke --function-name "${FN}:live" \
    --cli-binary-format raw-in-base64-out \
    --payload '{"body":"{\"message\":\"Hello\",\"conversationHistory\":[]}"}' \
    --query ExecutedVersion --output text /dev/null
done | sort | uniq -c
```

```bash
aws logs tail "/aws/lambda/${FN}" --since 10m \
  --filter-pattern '?"Using model" ?"Bedrock response" ?REPORT ?Error'
```

قارن بحسب الإصدار في السجلات، خصوصًا النموذج و`REPORT Duration` باستثناء `Init Duration`. نسبة 10% تعطي عادة نحو 1–6 من 30. كرّر عند نقص العينات، ثم قرّر وفق المعايير.

5. اضبط `stable_version = "2"` و`canary_weight = 0`. راجع تحديث الاسم المستعار وزوال `routing_config`، ثم تحقّق من أن الطلبات كلها تصل إلى 2.
6. ارجع إلى `stable_version = "1"` وقِس الزمن. يبقى Nova Lite في الإصدار 1 ولو كانت الإعدادات تذكر Nova Micro. أي إصلاح لاحق ينشئ إصدارًا جديدًا بينما يشير الاسم إلى Blue.
7. لاحظ الفرق بين الحالة والشيفرة عند تغيير الاسم عبر CLI. سجّل ما ستطابقه ثم عالج الفرق.

```bash
aws lambda update-alias --function-name "${FN}" --name live --function-version 2
terraform plan
```

#### 2-2 — الاستعانة بوكيل وموافقة الإنسان

كرّر المراحل مع Copilot أو Gemini CLI أو Claude Code بالموافقة اليدوية. أوقف العمل قبل التطبيق وبعد اختبار canary وقبل التحويل أو الرجوع. افحص أولًا الحساب دون معرّف وموارد الخطة والاستبدال، ثم الأعداد والأخطاء والزمن والتوصية، وأخيرًا خطة التحويل والتوجيه الفعلي. اختر تغيير Green ومعايير مختلفة عن 2-1.

```text
ساعدني في نشر Lambda لتطبيق simplechat باستخدام Blue/Green عبر الاسم live. اعمل في simplechat/terraform واتبع القسم 2-1 من lectures/07/problem.md.

تغيير Green: <مثال: ضبط maxTokens على 16 لبتر الرد>
معايير القبول: <مثال: صفر أخطاء، الزمن لا يتجاوز ضعف Blue، ولا قطع حسب stopReason>

توقّف وأبلغني قبل تطبيق Green وبعد اختبار canary وقبل تطبيق التحويل أو الرجوع. انتظر موافقتي الصريحة في كل مرة. اعرض الخطة ثم جدول الأعداد والأخطاء والأزمنة بحسب الإصدار مع توصية مبررة. طبّق ملف الخطة الذي وافقت عليه فقط ودون -auto-approve. تجنّب terraform destroy وأوامر الحالة وforce-unlock وتغيير إعدادات AWS. عدّل فقط terraform.tfvars والملفات التي يتطلبها Green. أخفِ المعرّفات والبريد والرموز. توقّف واسأل عند أي اختلاف غير متوقع.
```

يستخدم الوكيل صلاحياتك. اقرأ الأوامر ومخرجاتها قبل الموافقة. حدّ 16 رمزًا قد يبتر ردًا من 30–50 رمزًا حتى دون أخطاء. افحص الرد و`stopReason`. دوّن الوكيل والتعليمات والتقارير والقرارات والأخطاء ومخالفة القواعد والفروق عن 2-1.

### تسليم الواجب

في [answer.md](answer.md) سجّل مستواك والعمل والنتائج والأسئلة. ميّز استخدام الذكاء الاصطناعي عمّا تحقّقت منه بنفسك. ادفع إلى `lec07`.

## المراجع

- [مسار Terraform](https://developer.hashicorp.com/terraform/intro/core-workflow) · [خلفية S3](https://developer.hashicorp.com/terraform/language/backend/s3) · [مزوّد AWS](https://registry.terraform.io/providers/hashicorp/aws/latest/docs)
- [AWS CLI وSSO](https://docs.aws.amazon.com/cli/latest/userguide/cli-configure-sso.html) · [أسعار Bedrock](https://aws.amazon.com/bedrock/pricing/) · [Secrets Manager](https://docs.aws.amazon.com/secretsmanager/latest/userguide/create_secret.html)
- [Gemini](https://ai.google.dev/gemini-api/docs/text-generation) · [حدود Gemini](https://ai.google.dev/gemini-api/docs/rate-limits)
- [إصدارات Lambda](https://docs.aws.amazon.com/lambda/latest/dg/configuration-versions.html) · [التوجيه الموزون](https://docs.aws.amazon.com/lambda/latest/dg/configuring-alias-routing.html) · [مورد الاسم المستعار](https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/lambda_alias)
- [إعادة بناء Codespaces](https://docs.github.com/en/codespaces/developing-in-a-codespace/rebuilding-the-container-in-a-codespace)
