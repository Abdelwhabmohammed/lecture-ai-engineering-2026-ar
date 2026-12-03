# المحاضرة 08 — تسجيل التغييرات وإيقاف التراجع ببوابة الجودة

## الأهداف

سجّل كل تقييم في MLflow مع النموذج والتعليمات والبيانات المرجعية والأدوات وإصدار مجموعة التقييم والنتائج. استخدم بوابة الجودة لاكتشاف تراجع لا تكشفه الاختبارات، وقارن التشغيلات والتتبّعات لتحديد سببه. اعمل في GitHub Codespaces على نسختك المتفرعة. استخدم مفتاح Gemini من المحاضرة 01. يعمل MLflow داخل Codespaces دون حساب إضافي.

## بوابة الجودة وخط الأساس

يوقف `app/gate.py` التغييرات التي لا تحقق المعايير قبل الدمج. تبدأ المرحلة 0 باختبارات سريعة ومقارنة الإعدادات دون استدعاء النموذج. بعد نجاحها، تولّد المرحلة 1 إجابات لثلاث حالات تراجع (عادةً ردان أو ثلاثة وردّ بحث لكل حالة) وتفحصها بقواعد برمجية. تكفي حالة فاشلة لإيقاف البوابة.

تشترط القواعد مرجعًا يذكر المحاضرة والصفحة، واستدعاء `search_materials`، ونتيجة بحث دون `error`، ومرجعًا للمحاضرة المتوقعة. للتحقق من معنى الإجابة ارجع إلى المحاضرة 04.

يحتوي ملف خط الأساس بصمة البداية لهذه اللغة. توجد قياسات المحاضر الثلاثة للنسخة اليابانية في `japanese_reference`. لمقارنة القياسات في لغتك استخدم تشغيل STEP 1.

## الملفات

- يشغّل [app/gate.py](../../app/gate.py) البوابة ويسجّل في MLflow. تعدّله في الواجب التطبيقي.
- [حالات التراجع](../../data/eval/lec08_regression.jsonl): سؤال من كل محاضرة من 01 إلى 03. [الإعدادات](../../data/eval/lec08_gate.json): الإصدار والقواعد. [خط الأساس](../../data/eval/lec08_baseline.json): البصمة والقياسات المرجعية.
- احذف سطرًا من [app/agent.py](../../app/agent.py) في STEP 2 وأعده في STEP 3.
- [gate.yml](gate.yml) قالب GitHub Actions للواجب المتقدم.

## التمرين (30 دقيقة)

التحضير والخطوات حتى STEP 4 تستغرق نحو 23 دقيقة.

### التحضير — إنشاء lec08 (3 دقائق)

اختر **Sync fork → Update branch** في نسختك إذا ظهر تحديث. شغّل في Codespaces:

```bash
git switch main
git pull --no-rebase
git switch -c lec08
uv sync --frozen
```

هيّئ MLflow قبل الدرس. قد يستغرق التنزيل الأول نحو 40 ثانية. تأكّد من ظهور `3.18.0`.

```bash
uv run --with mlflow==3.18.0 python -c "import mlflow; print(mlflow.__version__)"
```

احفظ تغييراتك السابقة في commit قبل تبديل الفرع. إذا كان موجودًا استخدم `git switch lec08`. عند تعارض pull استخدم `git merge --abort` ثم ابدأ من الوسم.

#### البدء من الوسم إذا بقي عمل سابق

```bash
git fetch -f https://github.com/matsuolab/lecture-ai-engineering-2026-ar.git tag lec08-start
git switch -c lec08 lec08-start
uv sync --frozen
```

استخدم هذه الطريقة أيضًا عند تعارض Sync fork. لا تستخدم **Discard commits** حتى تحتفظ بعملك.

### STEP 1 — تشغيل البوابة وتسجيل تشغيل مرجعي (6 دقائق)

```bash
uv run --with mlflow==3.18.0 python -m app.gate
```

هذا مثال. تختلف الإجابات والأوقات من تشغيل إلى آخر.

```text
[decision] نجحت جميع حالات التراجع.
```

في `[config]`، الأحرف الـ12 بعد `instructions` هي بصمة `INSTRUCTIONS` في `app/agent.py`. يتغير المعرف حتى عند تغيير حرف. قد تظهر فروق من واجب سابق ويمكنك المتابعة.

افتح طرفية أخرى بـ **+** لتشغيل MLflow. ارجع إلى الأولى للأوامر التالية.

```bash
uv run --with mlflow==3.18.0 mlflow server --backend-store-uri sqlite:///.cache/mlflow/mlflow.db --port 5000
```

عند ظهور `127.0.0.1:5000` اختر **Open in Browser** أو أيقونة الكرة الأرضية في **Ports**. افتح تشغيلك في `lec08-gate`. افحص المعلمات (`model` و`model_version` و`instructions_sha` و`tools_sha` و`index_sha` و`embedding_model` و`rag_top_k` و`eval_set` و`eval_set_sha` و`judge`) والمقاييس (`pass_rate` و`citation_rate` و`requests_per_question` وعدد الرموز ومتوسط زمن الاستجابة ووسيطه وأقصاه). فتّش عن `lecture` و`page` و`citation` عند توفره في نتائج `search_materials`.

```text
Agent.run_sync          (تشغيل الوكيل)
  Agent.run
    GoogleModel.request (يطلب النموذج البحث)
    search_materials    (يعيد المحاضرة والصفحة)
    GoogleModel.request (يكتب النموذج الإجابة)
```

### STEP 2 — إحداث تراجع وفحصه (8 دقائق)

احذف هذا السطر وحده من `INSTRUCTIONS` في `app/agent.py`:

```text
- استخدم المرجع في حقل `citation` مع كل دليل عندما يكون متاحًا. وإلا فاذكر المحاضرة والصفحة. ميّز بين الأمثلة والإجابات الخاطئة والمواصفات السابقة الواردة في المواد.
```

```bash
git diff app/agent.py
uv run pytest -q
```

تستخدم الاختبارات نموذجًا حتميًا، فقد تنجح حتى عندما يحذف النموذج الحقيقي المراجع. شغّل البوابة وافحص رمز الخروج.

```bash
uv run --with mlflow==3.18.0 python -m app.gate --name no-citations
echo $?
```

```text
[decision] فشلت 3 حالات تراجع. أوقفت البوابة التغيير. (رمز الخروج 1)
```

يعني 0 النجاح و1 فشل اختبار أو قاعدة. قد يختفي المرجع أو يتغير تنسيقه. تقبل البوابة تسميات المصادر المخزنة وصيغة مثل `Lecture 2 · PDF p.52`. رقم الصفحة وحده لا يكفي. قارن `instructions_sha` و`citation_rate` بين STEP 1 و`no-citations`. إذا أعاد البحث صفحات ولم تذكرها الإجابة، يشير التتبّع إلى مرحلة توليد الإجابة.

### STEP 3 — إعادة التعليمات والتشغيل مرة أخرى (3 دقائق)

```bash
git restore app/agent.py
git diff app/agent.py
```

إذا بدأت من نسخة الدورة، يؤكّد diff فارغ العودة إليها. إذا كانت لديك تعديلات مقصودة فأعد السطر المحذوف وحده.

```bash
uv run --with mlflow==3.18.0 python -m app.gate --name restored
```

قارن مع STEP 1. يفترض أن تتطابق بصمات نقطة البداية. عند اختلاف المخرجات افحص الحالة الفاشلة ثم أعد المحاولة.

### STEP 4 — التسليم وإيقاف Codespaces (3 دقائق)

اكتب النتائج في [answer.md](answer.md):

```text
- نجح STEP 1 وSTEP 3 وفشل STEP 2 في المرجع والمحاضرة المتوقعة. تغيّر instructions_sha وظل البحث يعيد صفحات.
```

```bash
git add -A
git commit -m "Lecture 08 exercise"
git push -u origin lec08
```

افتح PR من `lec08` إلى `main` داخل نسختك. سلّم ما أكملت وواصل في الفرع نفسه. يتجاهل Git سجلات MLflow المحلية. أوقف MLflow بـ **Ctrl+C** في طرفيته، ثم اختر **Stop Current Codespace**.

### استكشاف المشكلات

- إذا استمر حدّ الطلبات بعد إعادة المحاولة كل 30 ثانية، انتظر نحو دقيقة وأعد التشغيل. إذا غاب المفتاح فأضف سر Codespaces ثم أعد تشغيله.
- استخدم `--with mlflow==3.18.0`. إذا كان المنفذ 5000 مشغولًا فأوقف خادمك السابق أو جرّب 5001. عند غياب التسجيلات افحص عنوان SQLite وشغّل من جذر المستودع. استخدم الطرفية الأولى للأوامر.
- إذا غاب `app.gate`، حدّث `main` ثم ادمجه في `lec08`. عند فشل المرحلة 0 سجّل اسم الاختبار. في المرحلة 1 افحص مقتطف الإجابة والتتبّع. أرسل العرض ورسالة الخطأ إذا تكررت المشكلة.

## الواجب — أكمل مستوى واحدًا

### الأساسي — تقييم النموذج الاحتياطي

غيّر `AIE_MODEL` وحده. ثلاث جولات تعني تسعة أسئلة.

```bash
AIE_MODEL=gemini-3.1-flash-lite uv run --with mlflow==3.18.0 python -m app.gate --repeat 3 --name backup-model
```

تحقّق من ظهور «النموذج» في الفروق. قارن مع STEP 1 في MLflow بالمقاييس `pass_rate` و`citation_rate` و`latency_sec` و`latency_sec_median` و`latency_sec_max` و`requests_per_question` و`input_tokens` و`output_tokens` و`model_version`. القيم الشاذة تغيّر المتوسط ولكل نموذج حصته. اكتب قرارك وسببه.

### التطبيقي — التحقق من الصفحات المسترجعة

في `check_answer` من `app/gate.py` استخرج المحاضرة وجميع الصفحات لكل مرجع، بما فيها القوائم مثل `Lecture 2 · PDF p.51, p.52`. قارنها بـ `retrieved` الذي يحتوي أزواج (المحاضرة، الصفحة المعروضة). إذا اختلف ترقيم الترجمة فاستعمل رقم المرجع الرئيسي. أضف قاعدة مثل `cited_pages_retrieved` واسمها في `CHECK_NAMES`. توقّع True للصفحة 52 وFalse للصفحة 99:

```bash
uv run python -c "from app.gate import check_answer; print(check_answer('Lecture 2 · ملف PDF المترجم, ص. 52', ['search_materials'], [], 2, {(2, 52)}))"
uv run python -c "from app.gate import check_answer; print(check_answer('Lecture 2 · ملف PDF المترجم, ص. 99', ['search_materials'], [], 2, {(2, 52)}))"
```

```bash
uv run --with mlflow==3.18.0 python -m app.gate --name new-rule
```

تأكّد من استمرار نجاح الحالات. تكشف القاعدة أرقام الصفحات المخترعة دون استدعاء آخر للنموذج.

### المتقدم — تشغيل البوابة في GitHub Actions

1. على `lec08` في نسختك، انسخ [gate.yml](gate.yml) إلى `.github/workflows/gate.yml`، احفظ commit وشغّل `git pull` في Codespaces.
2. إن كان **Actions** معطّلًا في نسختك ففعّله. في شاشة البداية تابع دون إنشاء سير عمل مستقل.
3. سجّل `GEMINI_API_KEY` في **Settings → Secrets and variables → Actions**. هذا سر مستقل عن Codespaces. دونه تعمل المرحلة 0 فقط.
4. أنشئ فرع اختبار واحذف السطر نفسه كما في STEP 2:

```bash
git switch -c lec08-gate-test
# Remove the same line as in STEP 2 and save app/agent.py.
git add app/agent.py
git commit -m "Remove citation instruction to test the gate"
git push -u origin lec08-gate-test
```

5. افتح PR من `lec08-gate-test` إلى `lec08` داخل النسخة نفسها. الطلبات من نسخ أخرى لا تستلم السر. افحص الفشل عبر **Details**، ثم ألغِ commit وتحقّق من النجاح.

```bash
git revert --no-edit HEAD
git push
```

6. أغلق طلب الاختبار. إذا لم تبدأ المهمة افحص **Settings → Actions → General → Actions permissions** ثم أرسل commit فارغًا لإعادة التشغيل. سجّل الفشل والاستعادة، وادرس مراجعة تغييرات البوابة ومجموعة التقييم عبر حماية الفروع أو CODEOWNERS.

### تسليم الواجب

دوّن المستوى والعمل والنتائج وما تحقّقت منه في [answer.md](answer.md). يمكنك استخدام الذكاء الاصطناعي. ادفع إلى فرع `lec08` نفسه.

## مراجع

- [تتبّعات MLflow وPydantic AI](https://mlflow.org/docs/latest/genai/tracing/integrations/listing/pydantic_ai/) · [استضافة MLflow](https://mlflow.org/docs/latest/self-hosting/)
- [حدود Gemini](https://ai.google.dev/gemini-api/docs/rate-limits)
- [GitHub Actions](https://docs.github.com/en/actions) · [أسرار Actions](https://docs.github.com/en/actions/how-tos/write-workflows/choose-what-workflows-do/use-secrets) · [CODEOWNERS](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-code-owners)
