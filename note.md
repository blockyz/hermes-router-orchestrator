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

## checkpoint جاری — qualification منتشر؛ تکمیل fit intake در اجرا

- دستور جدید مالک: ادامه سریع‌تر؛ بعد از هر بسته، نتیجه و باقی‌مانده در همین note ثبت شود، نه state موازی. HEAD شروع بسته `70e65fc2224836560c478d93aa5c96eb4eec0f2c`، master/remote برابر و tree تمیز تأیید شد. CI همین checkpoint هم [53076652980](https://github.com/blockyz/hermes-router-orchestrator/actions/runs/53076652980) موفق است.
- بسته fit intake پیاده شد: public profile اکنون `required_context_tokens`/`required_output_tokens` مثبت و integer غیرbool می‌پذیرد؛ context_budget سازگار و همزمان سخت‌گیرانه‌ترین مقدار اعمال می‌شود. generation cap اضافه نشد. child `deleg_e8f24159` تمام؛ RED دو مرحلهٔ 2 failure، GREEN ترکیبی 105/75.71s و پس از lint، 71/30.16s گزارش شد. parent diff runtime را بررسی و Skill را هماهنگ کرد.
- نصب تازه و CMD `python3 scripts/native_cli_acceptance.py --review --controls` واقعاً exit0: `native-cli-428d448eed64`؛ default16.123s/review11.461s/history0.920s. فقط contained synthetic AGENTIC؛ acceptance UNVERIFIED/settlement UNKNOWN/live NOT_TESTED. گیت parent **89 passed/5.20s** در `native-fit-intake-final.xml`، Ruff و docs links و diff-check موفق؛ آمادهٔ commit/push/CI. source runtime بعد از CMD تغییر نکرده.
- upstream #181146 با gh خوانده شد: OPEN، پاسخ جدید maintainer ندارد؛ seam جدید یا اجازهٔ activation نیست. گام بعد: گیت parent entry/schema/install/owner و docs، commit/push/CI همین بسته؛ سپس backlog مستقل. PC2–PC7 و Product Complete همچنان باز؛ 98% NOT_ESTABLISHED.

### بسته qualification قبلی — تأیید و منتشرشده

- منبع و شاخه دوباره بررسی شد: `X:/hermes-router-orchestrator`، master → origin/master، HEAD پیش از انتشار `3ddf8cfc2ab6269fbba7ef9bc2393220b5971c34`. تغییرات قبلی حفظ شدند؛ childهای interrupted ادعای review موفق ایجاد نمی‌کنند.
- شواهد دقیق Route-bound context/output/named-tools/repository، بازبینی اتمیک در claim، تطابق launch Provider/Model/Route، حفظ fit requirements در conversion و Scheduler subclass/alias پیاده‌اند. مسیر legacy نیز checked claim دارد. [گزارش و traceability](docs/ROUTE_REQUIREMENT_EVIDENCE.md).
- شواهد واقعی نهایی خوانده شد: `data/verification/route-requirements-final-stable.xml` دارای **1347 testcase یکتا + 3 subtest**، صفر failure/error/skip؛ زمان XML **309.923s** (گزارش runner قبلی 310.18s). این affected integrated gate است، نه full/formal release.
- CMD تازه `native-cli-27dc7bb19f3c`: default **10/10، 13.443s**؛ review **12/12، 9.329s**؛ history API controls جدا **9/9، 0.364s**؛ همه exit0. `result.json` PASS، semantic acceptance UNVERIFIED، settlement UNKNOWN، live NOT_TESTED. تطابق فعلی 49/49 hash runtime و bytes فایل Skill مستقلاً تأیید شد؛ fixture جانشین پذیرش زنده نیست.
- Ruff فایل‌های تغییرکرده و canonical links (16 documents/174 links/0 errors) در ادامه مجدداً موفق شدند. گیت تازهٔ publication شامل onboarding/owner/legacy/requirement: **84 passed/14.90s**، exit0. گام بعد: stage explicit paths و diff/secret scan، commit/push، تأیید origin/master و CI همان SHA. انتشار کد انجام شد: commit `51f8764eb43f7a9138b1c516c00d4072d0dd082b` روی master به origin/master push شد؛ ls-remote همان SHA و tree تمیز را تأیید کرد. CI همان کد [53076521522](https://github.com/blockyz/hermes-router-orchestrator/actions/runs/53076521522) موفق، job 20s؛ این ویرایش بعدی فقط checkpoint است و CI کد به SHA بعدی تعمیم داده نشود.
- هیچ live Provider call، تغییر default profile/core، fixture substitute یا replay UNKNOWN انجام نشده. فرمول امتیازدهی و ۱۵ اصل تغییر نکرده؛ PC2–PC7 بسته نیستند. **Product Complete: NO؛ 98% NOT_ESTABLISHED.**

### انتشار قبلی — تاریخی

- `51d5d6d1cea625d7fa18ff883b4f88c65239641e` منتشر شد و CI [53066200270](https://github.com/blockyz/hermes-router-orchestrator/actions/runs/53066200270) موفق بود؛ این شاهد CI تغییر جاری نیست. جزئیات قبلی در `git show 3ddf8cfc2ab6269fbba7ef9bc2393220b5971c34:note.md` محفوظ است.

## شواهد سشن قطع‌شده — تاریخی

گیت قبلی 549/155.16s و CMD `native-cli-e69e8435e24e` در [گزارش یکپارچه](docs/OWNER_FLOW_RECONCILIATION.md) حفظ است. batchهای قبلی تمام شده‌اند؛ یافته qualification به‌صورت UNVERIFIED گزارش شده است. این شواهد با گیت تازه جمع نشوند.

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