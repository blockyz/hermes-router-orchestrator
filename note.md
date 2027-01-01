# تصمیم‌های جاری و checkpoint — ۲۰۲۷/۰۱/۰۱

## مرجع و فلو حاکم

- تنها منبع `X:/hermes-router-orchestrator`، شاخه `master`، مقصد `origin/master`. قبل از اثر root/branch/upstream/HEAD/status/worktrees/remotes بررسی شود؛ checkout/branch تازه، reset/clean/stash/force-push ممنوع. هیچ تغییر توسعه در نصب/profile/core یا پوشه دیگر. worktree قدیمی prunable مشاهده شد ولی استفاده/حذف نشد.
- **فلو مالک بر معماری و سیاست پشتیبان مقدم است:** درخواست ساده را Main فعلی جلسه مستقیم انجام می‌دهد، بدون Worker/classifier اضافه. پیچیده فقط برای خروجی/وابستگی/قابلیت/پذیرش موجه تجزیه می‌شود. هر Task/stage به ONE_SHOT/AGENTIC/HYBRID و Route واجد شرایط همان کار از inventory آماده اساین شود. Main نقش جلسه است، نه mode؛ نام تاریخی SeaLion/Sol تعیین‌کننده نیست.
- هدف کیفیت پذیرفته‌شده، بیشترین سرعت عملی و مصرف بهینه در حدود واقعی Provider/Model/account/pool است. معماری، plugin، delegation و اصول پشتیبان در صورت مانع‌بودن قابل بازبینی‌اند؛ فرمول v1.0 و ۱۵ اصل بی‌دلیل بازنویسی نشوند. ۹۸٪ هدف شواهدی است، نه درصد حاصل از شمارش تست/checklist؛ **NOT_ESTABLISHED**.
- Hermes مالک planning/lifecycle/tools/workspace/permission و timeout/retry/Retry-After/backoff/recovery/termination است. Router whitelist نوع درخواست، سقف تولید توکن، iteration/deadline پیش‌فرض یا engine retry/permission موازی ندارد. ایمنی بومی، تنظیم صریح کاربر و حدود واقعی پابرجاست؛ estimate ظرفیت generation cap نیست.
- Scheduler تنها انتخاب‌کننده Route و Resource Coordination مالک admission/grant است. AGENTIC طبق سیاست جاری حداقل ۵ RPM مؤثر + شواهد قابلیت می‌خواهد؛ ۱ RPM می‌تواند ONE_SHOT واجد شرایط باشد. موازی‌سازی منطقی با ظرفیت فیزیکی یکی نیست. UNKNOWN نامحدود نیست.
- پس از شکست/اتمام قطعی retry بومی و settlement مستقل، Scheduler متخصص واجد شرایط بعدی همان Task را انتخاب می‌کند؛ Main مجاز آخر، یک‌بار، با admission تازه، بدون recursion. **رد قطعی محتوای settled نیازمند transport exhaustion نیست و فقط Route مولد را حذف می‌کند، نه pool سالم.** UNKNOWN send/effect مجوز replay/fallback/release نیست. native FAILED/hook/model metadata certificate نیست.
- SQLite مرجع تاریخچه Task/Attempt/invocation/Route/Model/Provider/mode، زمان، کار/acceptance، خطا/retry/fallback/settlement و مصرف ورودی/خروجی ACTUAL/ESTIMATED/UNKNOWN است. شکست و هزینه قبلی حفظ شود؛ گزارش به LLM اضافه نیاز ندارد. transcript بومی یا journal همه ابزارها لازم نیست.
- initial assessment از مستندات منبع‌دار و شواهد موجود با قرارداد/فرمول فعلی است؛ نواقص UNKNOWN/CONFLICTING بماند. گزارش اجرا بعداً برای بهبود صریح/on-demand لیست است؛ shadow mode، scoring/promotion/activation خودکار و calibration کامل گیت اولیه نیستند. محاسبات عددی پیاده‌اند، pipeline empirical کامل نه؛ history عادی quality_score: NOT_PRODUCED. پارامتر PROVISIONAL واقعیت کالیبره نیست.
- فقط invocation صریح `/advanced-router-orc` وابستگی `advanced-router-orc`/`advanced_router_run` را بررسی می‌کند؛ نبودش diagnostic روشن است، نه substitute یا Host gate/plugin موازی. ordinary inference تغییر نکند. پذیرش فقط Windows Hermes CLI در CMD/PowerShell؛ نه Desktop. Docker/WSL لازم نیست.
- PiRouter/FreeAI بازنشسته؛ XAI و OAuthهای محفوظ بدون تغییر/benchmark. credential/profile/session نامرتبط حفظ شود. تخصیص تاریخی مجوز جاری یا سهمیه اثبات‌شده نیست. فعلاً live provider call جدید انجام نشده.

## دستور جاری تحویل محصول — آزمایش native، سپس vertical slice

- دستور جدید مالک: توقف گسترش scope/reporting؛ اول آزمایش اجرایی A: Advanced Delegation model_map با fallback بومی، سپس B: Delegation Provider حداقلی متصل به Scheduler، و فقط برای کمبود اثبات‌شده C: bridge فعلی. سپس فلو sequential چند Task از Skill/Main تا Scheduler/native/result/SQLite؛ scoring/inventory/safety محفوظ.
- baseline این اجرا `bb0ba7333f83cac0f6535c0b8503527a5488d2c1`؛ master/upstream origin/master، worktree قدیمی دست‌نخورده. هیچ مجوز live inference یا تغییر profile/core/credentials داده نشده؛ آزمایش‌ها contained/synthetic هستند.

## checkpoint اجرایی جاری

- دستور تحویل محصول جایگزین گسترش reporting است. آزمایش A واقعاً اجرا شد: Hermes1.1.2/Advanced Delegation1.4.0؛ A سه503 سپس B یک success و تحویل Main/CLI. شواهد `data/verification/delegation-experiment-7ec5073a7670`.
- typed SDK admission probe در public CMD: B denied → صفر send و refusal به Main (`delegation-experiment-6a52d8cd7d44`)، B allowed → یک send و تحویل (`delegation-experiment-6927548fcf35`). Middleware فقط دو entry برای سه send A دید؛ hidden coverage کامل نیست. همه synthetic، نه Scheduler qualification/live.
- vertical slice افزوده شد: native contract.tasks با Task ID/profile، اجرای ترتیبی توسط Scheduler/native موجود، جمع نتایج؛ dependency بدون managed_ready بلوکه و خروجی قبلی حفظ می‌شود. هیچ engine جدید و هیچ relabel ONE_SHOT نیست. public CMD نصب تازه `native-cli-b0541541945f`: دو Task first/second، worker/custom و review-worker/openai با pool مستقل؛ هشت check موفق، UNKNOWN hold حفظ. Pilot `native-cli-9d2cfddba9e1` با pool مشترک به‌درستی Task دوم را به‌علت UNKNOWN exposure رد کرد؛ شکست محفوظ است.
- گیت نهایی175 تست/21.16s موفق، Ruff و canonical links174/0 موفق؛ XML `data/verification/sequential-native-delivery-final2.xml`. CMD نهایی `native-cli-a8252a5331e1` multi/review/fit/missing-proof/history همه موفق؛ دو pilot combined به‌علت reuse pool دارای UNKNOWN شکست داشتند و محفوظ‌اند. استفاده از pool مستقل برای scenario تازه اصلاح شد، بدون settle/replay.
- child bounded تمام شد: `scripts/native_bounded_experiment.py` و bounded_llm_fixture.py تنها فایل‌هایش؛ `bounded-experiment-a37301e7f847` نه assertion موفق، native ctx.llm.complete با override مجاز A و fallback خالی، A503سه‌بار سپس Main/planner؛ route isolation DISPROVED. تغییر bounded adapter نیازمند تصمیم مالک است: same-route-only public option با retry بومی، نه private monkeypatch/HTTP retry engine.
- آزمایش B تمام و شواهد خوانده شد: `scheduler-delegation-experiment-e3b324414e71`، یازده check موفق؛ Scheduler واقعی A سپس B، ناسازگار صفر send؛ A503×3 سپس B success و تحویل CLI. chain از پیش محاسبه‌شده و route_task یک‌بار است؛ admission تازه/fallback production اثبات نیست. review یک P2 یافت: UNKNOWN ID دیرهنگام خروجی قبلی را حذف می‌کرد؛ همه IDها پیش از اجرا validate و exception بعدی با خروجی قبلی/UNKNOWN حفظ شد. شش regression رفع و 15 تست focused موفق شدند.
- گیت resume runtime/installer/recovery/history **592 passed /97.06s**، `data/verification/delivery-directive-resume-runtime.xml`؛ docs/owner/scoring-math/sequential **29 passed /0.79s** (با گیت قبل همپوشان؛ جمع نشوند). Ruff همه فایل‌های candidate و links174/0 موفق. CMD نصب تازه `native-cli-facc93f4a8e8`: multi، review، fit، missing-proof و history controls همه موفق. هیچ full-repo/live یا تغییر scoring/Bible ادعا نیست.
- فایل‌های والد: desktop_router/native_entry.py و __init__.py، tests/test_native_sequential_delivery.py، scripts/native_cli_acceptance.py، scripts/native_delegation_experiment.py و delegation_admission_fixture.py، Skill. staging/commit/push انجام نشده؛ HEAD baseline bb0ba73. profile/core/credentials/live بدون تغییر. ONE_SHOT/HYBRID، recovery/main-last، پذیرش معنایی و production admission هنوز کامل نیستند؛ Product Complete:NO.
- تاریخچه کامل checkpoint قبلی: `git show bb0ba7333f83cac0f6535c0b8503527a5488d2c1:note.md`. lineage23a2822 و filters ab1657e قبلاً push/CI موفق بودند؛ این‌ها دلیل پایان محصول نیستند.

## باقی‌مانده واقعی

[وضعیت یکتا](docs/PROJECT_STATUS.md)، [backlog](docs/PRODUCT_COMPLETION_BACKLOG.md)، [تعریف محصول](docs/PRODUCT_DEFINITION.md)، [قرارداد](docs/PRODUCT_CONTRACT.md)، [فهرست](docs/README.md)، [ممیزی فرمول](docs/SCORING_IMPLEMENTATION_AUDIT.md).

- **T1 منتشرشده:** telemetry append-only/error metadata و readiness harness، `cc9391c1d8e8f7a24ddc127d54fab35230de3eba`؛ observation نه exhaustion.
- **T2/PC2–PC4 باز:** bridge/recovery component موجود؛ producer معتبر public whole-attempt settlement و exhaustion متصل نیست. native heartbeat می‌تواند FAILED/ready را قبل از پایان inner worker بدهد حتی بدون Router deadline؛ unknown آزاد نشود. upstream #181146 درخواست ارسال‌شده است نه seam پیاده. انتظار آن نباید intake/inventory/reporting/dependency/install را متوقف کند.
- **T3/PC3–PC5 باز:** مسیر عمومی native هنوز یک AGENTIC Task است؛ ONE_SHOT same-route-only bounded access، HYBRID/dependencies، queue/parallel و continuation admission کامل بازند. ctx.llm.complete auxiliary recovery می‌تواند Route عوض کند؛ tool-less child یا max_iterations=1 وان‌شات واقعی نیست. از HTTP loop/private patch به عنوان workaround استفاده نکن.
- **T4/PC6–PC7 باز:** public CMD modes/fallback/dependencies/permission/UNKNOWN کامل، سپس live Skill-only fixture با qualification/capacity جاری، گیت‌های لازم و independent review/publication. خروجی ساده/build سایت جانشین نیست. **Product Complete: NO؛ 98% NOT_ESTABLISHED.**

## اثرهای نامطمئن و fixture

- Run `32cfccce314e36d82d7ea1f1dddecefbcd7d053821962aa0e1beaf5bdab625ff` UNKNOWN؛ بدون reconciliation معتبر replay/settle نشود. CONSUMED صرفاً accounting محلی، نه پایان/هزینه/محتوای بالادست. synthetic success جدید هم hold UNKNOWN دارد. Run قدیمی برای تکمیل accounting تکرار نشود.
- Registry repair تاریخی ۶۶ رکورد/۲۳ Attempt توصیفی است، نه quality score؛ previous tasks:0/5 checklist گفتگو بود. evidence قبلی برای پرکردن registry دوباره benchmark نشود.
- `examples/puzzle-brick` فقط fixture Skill؛ Main/subagent جایگزین حق تکمیل مستقیم ندارد. calculator blank/decimal قبلاً شکست داشت؛ برند/طراحی پذیرفته نشده. نیازهای کامل fixture و chronology در Git زیر محفوظ است. درخواست تازه فقط از Skill با admission جاری؛ digest تحویل با ledger و build/رفتار مستقل مقایسه شود. دستورات pnpm تاریخی PASS نسخه جدید نیستند.

## تاریخچه غیرهنجاری محفوظ

متن کامل پیش از فشرده‌سازی: `git show 3e112550873fe840bf3b88d550a7f165a9c8749f:note.md`؛ chronology قدیمی‌تر `git show 328ad8423290550e0f46e69cb914a7dcf09566f9:note.md` و `git show 30b121f2dab613d1e47d101bdcfeb7475068f71b:note.md`. به‌جای افزودن heading جاری متناقض، همین checkpoint را جایگزین کن. latest HEAD و remote را دوباره بررسی کن، ادعای push از note تاریخی نگیر.