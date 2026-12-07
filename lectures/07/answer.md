# إجابات المحاضرة 07

## التمرين

<!-- اترك الخطوات غير المكتملة فارغة. أخفِ معرّف الحساب والبريد والرموز وكلمات المرور وعنوان التطبيق. ARN في نتيجة STS يتضمن البريد. استخدم أمر الإخفاء في البند 5 من STEP 3. -->

استخدم أمر الإخفاء في البند 5 من STEP 3 لمقتطفات الخطة.

- السطر الأخير من خطة STEP 3
- جزء STEP 3 من `# aws_lambda_function.chat will be created` إلى قوس الإغلاق

```text
Plan: 36 to add, 0 to change, 0 to destroy.
# aws_lambda_function.chat will be created
  + resource "aws_lambda_function" "chat" {
      + architectures                  = (known after apply)
      + arn                            = (known after apply)
      + code_sha256                    = (known after apply)
      + filename                       = "./.build/chat_lambda.zip"
      + function_name                  = "simplechat-chat"
      + handler                        = "index.lambda_handler"
      + id                             = (known after apply)
      + invoke_arn                     = (known after apply)
      + last_modified                  = (known after apply)
      + memory_size                    = 128
      + package_type                   = "Zip"
      + publish                        = false
      + qualified_arn                  = (known after apply)
      + qualified_invoke_arn           = (known after apply)
      + region                         = "us-east-1"
      + reserved_concurrent_executions = -1
      + response_streaming_invoke_arn  = (known after apply)
      + role                           = (known after apply)
      + runtime                        = "python3.14"
      + signing_job_arn                = (known after apply)
      + signing_profile_version_arn    = (known after apply)
      + skip_destroy                   = false
      + source_code_hash               = "97za2F2JQ5p2DkQFhVZZKgsRebHPG5rElraaqnXIPoM="
      + source_code_size               = (known after apply)
      + tags_all                       = {
          + "Environment" = "Dev"
          + "ManagedBy"   = "Terraform"
          + "Project"     = "simplechat"
        }
      + timeout                        = 30
      + version                        = (known after apply)

      + environment {
          + variables = {
              + "MODEL_ID"                = "us.amazon.nova-lite-v1:0"
              + "SHARED_BEDROCK_ROLE_ARN" = "arn:aws:iam::<ACCOUNT_ID>:role/simplechat-shared-bedrock"
            }
        }

      + ephemeral_storage (known after apply)

      + logging_config (known after apply)

      + tracing_config (known after apply)
    }
```

- السطر الأخير من تطبيق STEP 4 و`cloudfront_distribution_id`
- أول سطر من curl قبل الدخول في STEP 5
- سجلات Lambda المرشّحة في STEP 5

```text
Apply complete! Resources: 36 added, 0 changed, 0 destroyed.
cloudfront_distribution_id = "ET9R6LZYX3OHI"
HTTP status: 401 (unauthenticated POST)
Using model: us.amazon.nova-lite-v1:0
Bedrock response usage: inputTokens=5, outputTokens=89, totalTokens=94 (response text omitted)
REPORT Duration: 5496.52 ms, Billed Duration: 5842 ms, Memory Size: 128 MB, Max Memory Used: 92 MB
```

- الملاحظات والأسئلة: CloudFront صار Deployed. يحتوي Terraform state على 36 موردًا مُدارًا و8 مصادر بيانات. الصفحة متاحة عبر CloudFront، لكن واجهة التسجيل الذاتي معطّلة؛ المستخدم المسموح به سجّل الدخول بعد دعوة Cognito. نجح طلب الدردشة المسجّل، بينما رُفض الطلب غير المسجّل بـ401.

## الواجب

- المستوى الذي وصلت إليه: الأساسي فقط.
- ما نفّذته وملاحظاتك: راجعت خطة AWS، بنيت الواجهة، طبّقت الخطة، اختبرت الدخول والرد والسجلات. لم أنفذ المستويات الأعلى.
- نتائج الأساسي:
  - العمل: التطبيق يعمل في `us-east-1` باستخدام `us.amazon.nova-lite-v1:0`.
  - الوصول: الصفحة عامة عبر CloudFront؛ `POST /chat` يتطلب رمز Cognito. إنشاء الحساب الذاتي معطّل، والمستخدم المسموح به يُنشأ بدعوة.
  - البنية: 36 موردًا مُدارًا: CloudFront وS3 للواجهة، Cognito للمصادقة، API Gateway، Lambda، IAM، وCloudWatch Logs. توجد أيضًا 8 مصادر بيانات في الحالة.
  - التقدير الشهري: افتراض 100 مستخدم × 10 أسئلة × 20 يومًا = 20,000 سؤال. عيّنة الاختبار الواحدة استخدمت 5 رموز إدخال و89 إخراج. بافتراض السعر المرجعي لـNova Lite v1 البالغ $0.06 لكل مليون رمز إدخال و$0.24 لكل مليون رمز إخراج، يكون تقدير استدلال Bedrock نحو $0.43 شهريًا إذا كانت كل الأسئلة مماثلة للعيّنة (20,000 × (5×0.06 + 89×0.24) ÷ 1,000,000). هذا افتراض تقريبي وليس تقديرًا كاملًا؛ يزيد الإدخال مع سجل المحادثة، كما أن صفحة الأسعار الحالية قد تعرض طرازات أو مستويات مختلفة. تحقّق من سعر النموذج الفعلي وقت التسليم، وأضف تكاليف Lambda وAPI Gateway وCloudFront وS3 والسجلات قبل أي خصم للحصة المجانية؛ راجع [أسعار Bedrock](https://aws.amazon.com/bedrock/pricing/).
- استخدام الذكاء الاصطناعي وما تحقّقت منه بنفسي: ساعد الذكاء الاصطناعي في مراجعة الخطة والتطبيق وفحص API والسجلات. أكّد المستخدم بنفسه نجاح تسجيل الدخول وظهور رد في الواجهة. حُجبت معرّفات الحساب والبريد والرابط وكلمات المرور.

### التطبيقي

- التغيير وسببه
- فروق الخطة (السطر الأخير والموارد)
- نتيجة السؤال نفسه قبل التغيير وبعده
- طريقة الرجوع ونتيجته

### المتقدم 1

- المزوّد والنموذج
- المصادقة وصيغ الطلب والرد
- طريقة تمرير المفتاح دون قيمته
- الخطأ وسببه ودليل إصلاحه
- النتيجة، مثل السجلات
- الاستعادة قبل المتقدم 2 (ختام الخطة و`Using model:`)

### المتقدم 2

<!-- أخفِ معرّفات الحساب والبريد. استخدم أمر STEP 3 لمقتطفات الخطة. -->

- 2-1 المعايير قبل Green والتغيير
- 2-1 خواتيم خطط الاسم المستعار والاختبار والتحويل والرجوع
- 2-1 عدد الطلبات حسب الإصدار والفروق المرصودة
- 2-1 القرار وسببه وزمن الرجوع
- 2-1 الاختلاف عند التعديل خارج Terraform وكيفية مطابقته
- 2-2 الوكيل والتعليمات
- 2-2 التقارير والقرارات عند النشر والاختبار والتحويل
- 2-2 أخطاء الوكيل أو مخالفاته والفروق عن 2-1

## التنظيف

- الحالة: تم في 2026-12-07. حُذفت موارد التطبيق الـ36 بخطة التدمير المحفوظة التي تمت مراجعتها.
- نتيجة التدمير: `Apply complete! Resources: 0 added, 0 changed, 36 destroyed.` (طُبّقت الخطة المحفوظة بدل إعادة حسابها بأمر `terraform destroy`).
- السطر الأخير من حذف حاوي الحالة: `حُذف الحاوي simplechat-tfstate-<ACCOUNT_ID>-us-east-1.`
