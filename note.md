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

## checkpoint جاری — T2: seam upstream درخواست شد؛ بررسی نصب در جریان

- مبنا `57c098b0fc7d2bb6c2646d03dcad1f68aa120e82`، master/upstream تمیز؛ منبع و worktrees/remotes تأیید شدند. OAuth workflow رفع و انتشار قبلی تأیید است. CI اصلاح note روی `5ef64cf`، run 53045990363 SUCCESS/23s؛ checkpoint بعدی را با CI همان SHA اشتباه نگیر.
- مالک اجازه داد اقدام لازم برای رفع مانع انجام شود. duplicate search روی issues/PRها مورد هم‌موضوع نشان نداد؛ درخواست عمومی [181146](https://github.com/NousResearch/hermes-agent/issues/181146) با gh ایجاد و state OPEN/author blockyz مستقلاً بررسی شد. [متن دقیق درخواست](docs/NATIVE_RECEIPT_UPSTREAM_REQUEST.md) seam کمینه settlement مستقل و exhaustion مستقل، نه every-wire universal gate، می‌خواهد. ارسال issue رفع runtime نیست؛ UNKNOWN آزاد نشد.
- child `sa-0-15fea392` / `deleg_334b0080` تمام شد؛ مدل soli xi/custom، بدون تغییر فایل یا inference. producer معتبر نیافت؛ counterexample مشخص: child_run timeout با future ناتمام و close_deferred به lifecycle FAILED/ready نگاشت می‌شود. ONE_SHOT auxiliary هنوز fallback بین Route دارد. [یافته دقیق](docs/NATIVE_RECEIPT_INSTALLED_FINDINGS.md) و [comment upstream](https://github.com/NousResearch/hermes-agent/issues/181146#issuecomment-8266717120). فعال‌سازی Router-only امن نیست؛ UNKNOWN حفظ شد. هیچ child/process pending نیست.
- گیت docs: 16 سند/190 لینک/0 خطا؛ 14 passed/0.68s و diff سالم. انتشار این بسته پس از گیت نهایی انجام شود؛ runtime تغییر نکرد و CLI قبلی بی‌دلیل تکرار نشد. آخرین synthetic CLI 10/10 + review 12/12، controls جدا 9/9، parity 49/49؛ acceptance UNVERIFIED و settlement UNKNOWN. قدم بعد پاسخ/قابلیت upstream و اتصال producer واقعی با تست CMD است، نه جعل certificate.
- فقط CMD/PowerShell CLI پذیرش است. هر تسک پس از تست به master push و SHA بررسی شود. سقف اعلامی مالک ۱۰۵ request؛ SeaLion option قبلاً resolve نشد و child واقعی soli xi بود؛ هویت مدل جدید بدون اثبات SeaLion نیست. کار پیچیده و کنترل کیفیت با Main. T2–T4/PC2–PC7 بازند.

## تاریخچه محفوظ در Git — غیرهنجاری

- متن کامل checkpoint پیش از این فشرده‌سازی: `git show 30b121f2dab613d1e47d101bdcfeb7475068f71b:note.md`؛ chronology کامل قدیمی‌تر: `git show 328ad8423290550e0f46e69cb914a7dcf09566f9:note.md`. سوابق حذف نشده‌اند و تصمیم جاری بر گزارش تاریخی مقدم است.
- runtime آخر `bf31825`؛ گیت 501 passed/126.52s و traceability در [checkpoint](docs/NATIVE_INTEGRATION_CHECKPOINT.md). onboarding و checkpointها تا `30b121f` منتشر شدند؛ CI آفلاین جای native/live نیست. لایسنس بدون تصمیم مالک انتخاب نشود.

## باقی‌مانده واقعی و اقدام بعد

[backlog تفصیلی](docs/PRODUCT_COMPLETION_BACKLOG.md)، [وضعیت](docs/PROJECT_STATUS.md)، [قرارداد](docs/PRODUCT_CONTRACT.md)، [تعریف محصول](docs/PRODUCT_DEFINITION.md)، [فهرست اسناد](docs/README.md).

- **T1 بسته/منتشرشده:** telemetry append-only، metadata خطای بومی redacted و readiness harness؛ hook مشاهده است، نه اثبات exhaustion. انتشار `cc9391c1d8e8f7a24ddc127d54fab35230de3eba`.
- **T2 باز، PC2–PC4:** native bridge و `execute_native_recovery` component موجودند؛ handler عمومی یک AGENTIC Task است. producer عمومی معتبر whole-attempt settlement و native exhaustion در build بررسی‌شده موجود/متصل اثبات نشده. callback از application trusted فقط container است، از FAILED/hook/model metadata پر نشود. recovery جدید بدون producer در handler فعال نشده است. [نیازمندی seam](docs/NATIVE_SEND_SDK_REQUIREMENTS.md) آماده و issue upstream #181146 ارسال/OPEN تأیید شده؛ هنوز پیاده نشده. مانع integration است، نه کمبود Provider.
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