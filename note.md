# تصمیم‌های جاری و checkpoint — ۲۰۲۷/۰۱/۰۱

## مرجع و قواعد ثابت

- منبع یکتا `X:/hermes-router-orchestrator`؛ شاخه `master`، مقصد `origin/master`. نصب پروفایل منبع توسعه نیست. پیش از تغییر root/HEAD/upstream/status/worktrees/remotes را بررسی کن؛ کار موجود را حفظ کن. بدون checkout/branch تازه، reset/clean/stash/force-push. هر تحویل مستقل پس از تست و ثبت شواهد commit/push و SHA راه‌دور بررسی شود.
- هدف **User Request → Skill → Successful Delivery** است؛ کیفیت پذیرفته‌شده مقدم، سپس سرعت و مصرف بهینه. تعداد تست یا کسر checklist درصد آمادگی/اطمینان نیست؛ هدف ۹۸٪ **NOT_ESTABLISHED** است.
- Main همان مدل انتخاب‌شده جلسه است؛ نام تاریخی SeaLion/Astra تعیین‌کننده نیست. Hermes مالک intent/planning، lifecycle، ابزار، workspace/permission و retry/backoff است. Router حلقه retry یا سامانه مجوز موازی نمی‌سازد. Scheduler تنها انتخاب‌کننده Route؛ Resource Coordination مالک admission/grant؛ SQLite مرجع اجرای قابل انتساب است.
- Router حق تحمیل whitelist نوع درخواست، محدودیت دایرکتوری، سقف تولید توکن، iteration یا deadline پیش‌فرض خودساخته ندارد. ایمنی بومی، تنظیم صریح کاربر و حدود واقعی Provider/Model/Protocol پابرجاست. fixtureهای exact/CSV/project الزامات عمومی نیستند؛ estimate ظرفیت generation limit نیست.
- پیش‌فرض یک Job/Task؛ تجزیه فقط برای خروجی/وابستگی/قابلیت/پذیرش واقعاً مستقل. ONE_SHOT برای کار bounded، AGENTIC با شواهد قابلیت و حداقل ۵ RPM مؤثر، HYBRID ترکیب مراحل. ۱ RPM فقط ONE_SHOT واجد شرایط؛ ظرفیت/صلاحیت/دسترسی جدا، UNKNOWN نامحدود نیست. موازی‌سازی منطقی از ظرفیت فیزیکی جداست.
- retry بومی به consent fallback وابسته نیست. فقط پس از شکست/اتمام قطعی بومی و settlement مستقل، Scheduler متخصص واجد شرایط بعدی همان قرارداد را انتخاب می‌کند؛ Main مجاز آخر، یک‌بار و بدون recursion. هر Attempt/admission تازه و انتساب هزینه‌های قبلی حفظ می‌شود. FAILED، hook یا callback container به‌تنهایی certificate نیست. UNKNOWN send/effect مجوز replay/fallback نیست.
- فقط فراخوانی صریح `/advanced-router-orc` وابستگی خارجی `advanced-router-orc`/`advanced_router_run` را بررسی می‌کند؛ نبود ابزار باید نام plugin و diagnostic روشن بدهد، نه پاسخ جایگزین یا plugin/Host gate موازی. ordinary inference تغییر نمی‌کند.
- پذیرش فقط Hermes CLI بومی Windows در CMD/PowerShell است؛ نه Desktop Hermes. Docker و WSL پیش‌نیاز نیستند. تست Python داخلی، help/version، synthetic transport و live Provider شواهد متفاوت‌اند.
- `examples/puzzle-brick` فقط fixture Skill است؛ Main یا subagent جایگزین حق تکمیل مستقیم آن را ندارد. build تنها پذیرش مسیر Skill نیست. نام/طراحی/محاسبه‌گر فعلی پذیرفته نشده؛ اجرای قبلی سایت را به نسخه تازه نسبت نده.
- شواهد کمینه redacted: Model/Provider/Route/Task/Attempt/invocation، مصرف ورودی/خروجی ACTUAL/ESTIMATED/UNKNOWN، زمان/خطا/fallback/settlement/acceptance. UNKNOWN صفر نیست. بررسی MI فقط on-demand، بدون benchmark تکراری، scoring/promotion/activation خودکار یا قضاوت LLM اضافه.
- [۱۵ اصل ثابت](docs/advanced-router-bible.md) و [فرمول v1.0](docs/Hermes-Initial-Model-Intelligence-Scoring-Contract-v1.0.md) تغییر نکنند. [adoption](docs/06-model-provider-intelligence-and-scoring.md) و [ممیزی](docs/SCORING_IMPLEMENTATION_AUDIT.md) وضعیت واقعی را جدا می‌کنند: محاسبات عددی پیاده‌اند، pipeline کامل empirical evidence نه؛ history عادی `quality_score: NOT_PRODUCED` است. پارامترهای PROVISIONAL کالیبره‌شده نیستند.
- core/credential/default-profile/session/providerهای نامرتبط حفظ شوند. PiRouter/FreeAI بازنشسته، XAI و OAuthهای محفوظ فعال/benchmark نشوند. live dispatch نیازمند binding و ظرفیت/مجوز جاری است؛ تخصیص موقت تاریخی مجوز جاری یا سهمیه اثبات‌شده نیست.

## checkpoint جاری — ادامه از a439649 (در حال اجرا)

- تأکید مالک در این سشن: پذیرش مهم در CLI است نه Desktop؛ بعد از هر تسک تست‌شده باید به master push شود؛ همین checkout مرجع یکتا و این note حافظه ادامه است. کار مستقل تا حد امکان به SeaLion سپرده شود؛ سقف اعلامی ۱۰۵ request در هر سشن، کار پیچیده/کنترل کیفیت با Main.
- شروع: master تمیز در `a439649`، دو commit جلوتر از origin/master؛ worktree قدیمی فقط prunable مشاهده شد. push مجدد واقعاً با exit 1 رد شد: OAuth فعلی scope `workflow` برای `.github/workflows/offline-checks.yml` ندارد. `git ls-remote` همچنان `328ad8423290550e0f46e69cb914a7dcf09566f9` را نشان داد. هیچ credential یا history دستکاری نشد؛ این مانع انتشار همه commitهای بعدی همان زنجیره است و هنوز رفع نشده.
- PC2/T2 به producer معتبر settlement/exhaustion وابسته و همچنان باز؛ به‌جای audit عمومی، PC5c مستقل برای fresh-install به child `sa-0-38172a08` / `deleg_2732e37a` سپرده شد: فقط installer و تست topical تازه، بدون note/docs/commit/push/profile/core/fixture. پاسخ هنوز دریافت نشده. option صریح `sealion-coding` پیش از اجرا با `Unresolved model option` رد شد؛ dispatch دوم با default انجام شد، هویت واقعی مدل تأیید نشده و نباید SeaLion گزارش شود مگر ثابت شود.
- Main گیت contained Windows CLI را با `python3 scripts/native_cli_acceptance.py --review --controls` اجرا کرد؛ process `proc_004dbd71edb6` با **exit 0** تمام شد. خروجی مستقل در `data/verification/native-cli-94f60148f4df/result.json` بررسی شد: default **10/10** (16.185s)، review **12/12** (10.587s)، controls جدا **9/9** شامل شش history assertion؛ parity نصب **49/49**. مجموع 31 assertion است نه 31 سناریو؛ دو managed chat از `hermes.exe` واقعی در Windows CMD اجرا شدند. fresh-home و synthetic؛ acceptance UNVERIFIED، settlement/exhaustion و usage UNKNOWN، live NOT_TESTED؛ holdها و منع replay حفظ شدند. این اجرا source runtime را تغییر نداد. child هنوز PENDING؛ پس از دریافت diff کامل را بررسی، فقط تست لازمِ اجرا نشده را انجام و publication blocker را حفظ کن. نتیجه این اجرا فقط همین lane باریک AGENTIC را پوشش می‌دهد، نه بسته‌های PC2–PC7.

## checkpoint پیشین — تاریخی، ادامه از 328ad84

مبنای این ادامه `328ad8423290550e0f46e69cb914a7dcf09566f9` روی master/upstream، شروع تمیز، root/remotes تأیید شد؛ worktree قدیمی prunable صرفاً مشاهده شد. مالک درخواست ادامه و یک ریویو مستقل قابل بررسی داد؛ ریویو مرجع هنجاری یا الزام تأیید نیست.

بسته مستقل اجرایی این ادامه: ورودی قابل فهم مخزن و کاهش شلوغی راهنمای فعال، بدون وانمودکردن پیشرفت native runtime. README قبلی واقعاً deadline قدیمی ۱۱۰ثانیه و محدودیت‌های fixture را عمومی جلوه می‌داد؛ `.github` و لایسنس ریشه در Git نبود. README با Quickstart، نمودار معماری، demo مصنوعی صریح و وضعیت native بازنویسی شد. workflow آفلاین Windows فقط smoke subset است، نه CLI/live acceptance؛ remote CI تا مشاهده run موفق ادعا نمی‌شود. لایسنس بدون تصمیم مالک انتخاب نمی‌شود. فایل‌های staging/wp2a/.backup کورکورانه حذف/جابجا نمی‌شوند چون برخی کد یا شواهد فعال‌اند.

سه تست onboarding ابتدا RED بودند: Quickstart نبود، note برابر 118019 بایت، workflow غایب. این یادداشت فشرده جایگزین chronology فعال شد؛ **سابقه کامل بدون حذف از Git در مبنای زیر موجود است**:

`git show 328ad8423290550e0f46e69cb914a7dcf09566f9:note.md`

گیت محلی همان فرمان CI: **14 passed/0.83s**، Ruff سالم؛ سه RED اولیه ثبت شد. اجرای remote CI هنوز مشاهده نشده. این بسته README/note/index/operator guide، workflow و تست onboarding را تغییر می‌دهد؛ runtime تغییر ندارد، suite 501 تکرار نشد. سابقه حذف نشده و با SHA بالا در Git موجود است. انتشار remote مسدود شد: commit محلی `4a70922` ساخته شد، ولی GitHub push را به علت نبود OAuth `workflow` scope برای فایل `.github/workflows/offline-checks.yml` رد کرد. remote تغییر نکرد؛ auth/credential دستکاری نشد. گیت نهایی **14 passed/4.96s**، Ruff و diff سالم، لینک ۱۶/۱۸۵/۰. برای انتشار این بسته باید credential فعلی از مسیر امن GitHub مجوز workflow بگیرد؛ token در چت دریافت نشود. T2–T4 بازند.

## آخرین تحویل runtime — منتشرشده و تاریخی معتبر

مبنا `b70d2f1a48bf5b5ffa8a408e1ab4801688e15643` → اصلاح `bf31825e19efb2ac8985e8e5f8841070618e7178` → ثبت انتشار `328ad8423290550e0f46e69cb914a7dcf09566f9`؛ هر دو push و SHA origin/master مستقل تأیید شدند، درخت آن زمان تمیز.

بررسی مستقل `deleg_6978e0a3` یافت restart همان Attempt بعد از لغو worker به IdempotencyConflictError می‌رسید. RED واقعی سپس lookup correlation ثابت پیش از scheduling و fence race متعارض افزوده شد. بدون launch/replay تازه و بدون تغییر history/reservation. گیت affected **501 passed/126.52s** در `data/verification/native-restart-drift-final.xml`، Ruff سالم. CLI `python3 scripts/native_cli_acceptance.py --review --controls`، شواهد `native-cli-368e839d1685`: default **10/10،15.626s**، review **12/12،10.104s**، API جدا **9/9،0.795s** و parity **49/49**؛ synthetic delivery، acceptance UNVERIFIED و settlement UNKNOWN. فرمول/Bible بدون تغییر؛ suite سراسری/formal/ممیزی عددی تازه اجرا نشد. [فرمان‌ها و traceability](docs/NATIVE_INTEGRATION_CHECKPOINT.md).

## باقی‌مانده واقعی و اقدام بعد

[backlog تفصیلی](docs/PRODUCT_COMPLETION_BACKLOG.md)، [وضعیت](docs/PROJECT_STATUS.md)، [قرارداد](docs/PRODUCT_CONTRACT.md)، [تعریف محصول](docs/PRODUCT_DEFINITION.md)، [فهرست اسناد](docs/README.md).

- **T1 بسته/منتشرشده:** telemetry append-only، metadata خطای بومی redacted و readiness harness؛ hook مشاهده است، نه اثبات exhaustion. انتشار `cc9391c1d8e8f7a24ddc127d54fab35230de3eba`.
- **T2 باز، PC2–PC4:** native bridge و `execute_native_recovery` component موجودند؛ handler عمومی یک AGENTIC Task است. producer عمومی معتبر whole-attempt settlement و native exhaustion در build بررسی‌شده موجود/متصل اثبات نشده. callback از application trusted فقط container است، از FAILED/hook/model metadata پر نشود. recovery جدید بدون producer در handler فعال نشده است. [نیازمندی seam](docs/NATIVE_SEND_SDK_REQUIREMENTS.md) آماده، issue upstream ارسال نشده. مانع integration است، نه کمبود Provider.
- **T3 باز، PC3–PC5:** ONE_SHOT same-route bounded access، HYBRID/dependencies، queue/parallel و continuation admission در مسیر متصل، تاریخچه و reproducible install کامل. public `ctx.llm.complete` در بررسی قبلی auxiliary recovery با تغییر Route داشت؛ نبود per-call کنترل معتبر را با loop HTTP یا private patch دور نزن. history بومی service-free/read-only و بسته‌بندی تست شده‌اند ولی بسته کامل بسته نیست.
- **T4 باز، PC6–PC7:** پذیرش public CMD کامل modes/fallback/dependencies/permission/UNKNOWN، سپس live Skill-only fixture با routes واجد شرایط و ظرفیت جاری؛ گیت‌های کامل/رسمی و independent review و انتشار نهایی. سناریوی ساده live یا build سایت جای این‌ها نیست.

قدم بعد از بسته onboarding: بر اساس نزدیک‌ترین deliverable قابل اجرا ادامه بده، نه audit عمومی برای یافتن هر bug یا checkpoint-only. اگر producer همچنان غایب است independent executable work را صریح جدا کن؛ هیچ UNKNOWN آزاد نشود. محدودیت عمومی every-wire همه backendها superseded است؛ launch/exposed-invocation admission و known-hard-rate enforcement مسیر خاص لازم، hidden-send coverage صادقانه UNKNOWN می‌ماند. اجازه ساده‌سازی معادل جعل settlement نیست.

**Product Complete: NO؛ PC2–PC7 باز؛ 98% NOT_ESTABLISHED.** numerical scoring یا activation خودکار مجاز نیست.

## اثرهای نامطمئن و fixture — حفظ شود

- Run تاریخی `32cfccce314e36d82d7ea1f1dddecefbcd7d053821962aa0e1beaf5bdab625ff` UNKNOWN است؛ بدون reconciliation معتبر replay/settle نشود. هیچ Run قدیمی برای تکمیل حسابداری دوباره اجرا نشود؛ CONSUMED فقط local accounting است، نه محتوا/هزینه/پایان بالادست.
- Runهای timeout تاریخی و local proxy 499 در chronology SHA بالا ثبت‌اند. تسویه local request اثبات upstream completion/tokens/billing یا مجوز replay نیست. آخرین native synthetic success نیز UNKNOWN hold دارد؛ موفقیت child آن را رفع نمی‌کند.
- Registry metadata repair قبلی ۶۶ رکورد/۲۳ Attempt توصیفی است، نه امتیاز کیفیت. `previous tasks: 0/5` شمارنده checklist گفتگو بود. شواهد قبلی برای پرکردن رجیستری دوباره benchmark نشوند.
- fixture calculator فعلی در بررسی مستقل blank و decimal شکست داشت؛ default ۲۳۱ کافی نبود. طراحی رج‌چین پذیرفته نشده. شرح خواسته: Persian RTL wall estimator با inputهای labelدار و واحد، محاسبه ceil فقط یک بار و بدون floating overcount؛ رد blank/negative/zero dimensions یا density و openings>=area؛ reset/aria-live و caveat. برند/CTA/طراحی نامتقارن deep petrol/clay/lime/ivory، دسترس‌پذیری/RTL در 320–1440، figure تعاملی محفوظ، یک H1 آجر پازلی، محمدپویا عیوضخانی، SSR/JSON-LD و SITE_URL guard حفظ شود. منبع تولید قزوین `https://tolid-ajorpazeli.rqo.ir/` و `/blog/1/` منقضی و نشانی متعارض؛ قیمت/شماره/تضمین/رتبه نساز؛ dry laying مشروط به مهندس.
- fixture فقط درخواست تازه از `/advanced-router-orc` با qualification/admission جاری؛ مقایسه digest فایل تحویلی با ledger و تست مستقل build/رفتار/Chrome لازم. دستورهای تاریخی `pnpm.cmd build`، `pnpm.cmd start -H 127.0.0.1 -p 3174`، `pnpm.cmd test` شواهد نسخه قدیم‌اند، نه PASS نسخه تازه.
