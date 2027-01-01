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

## دستور دائمی مالک و checkpoint اجرایی جاری

- آخرین دستور مالک: Agent مسئول فنی مستمر، مالک Product Owner؛ انتخاب روش داخلی برگشت‌پذیر/تست/adapter منبع نیازمند سؤال روتین نیست. core نصب‌شده/profile عادی، live/cost، تخریب، کاهش ایمنی و تغییر نیاز/فرمول همچنان مجوز می‌خواهد. گزارش فارسی. «ادامه بده» یعنی بازیابی همین وضعیت و ادامه؛ job تکرارشونده/کار پس‌زمینه نامحدود مجاز نیست.
- محصول ورودی natural-language دارد؛ مالک نباید JSON/Task/model/adapter/fallback دستی بدهد. Main ساده مستقیم، پیچیده با planning Skill؛ Scheduler انتخاب قطعی. Main-last اکنون **بازگشت مسئولیت به Main اصلی همان جلسه** است، نه child هم‌مدل؛ componentهای main_worker تاریخی معیار پایان این نیاز نیستند.
- baseline جاری27d72a1282d6cbece571877501d0749f16d1de35/master؛ origin و tree پاک/CI53165377596 موفق تأیید. core/profile/credential/live دست‌نخورده.
- قابلیت موجود و chronology تا27d72a1 در `git show 27d72a1:note.md`: چند AGENTIC مستقل، natural intake، read_file واقعی کنترل‌شده و handback فقط unsent proposal. dependency بدون literal managed_ready True مسدود؛ history/UNKNOWN محفوظ. native-cli-437fd1490b7d ترکیب multi/handback/simple/history موفق.
- native A/B و bounded آزمایش قبلی تکرار نشد: chain fallback static، admission تازه نیست؛ bounded A503×3 سپس Main، isolation رد. ONE_SHOT/HYBRID BLOCKED؛ stream workaround parity ندارد. upstream#181146 دوباره read-only بررسی شد: OPEN، بدون پاسخ جدید producer معتبر.
- increment جاری: required_context_tokens/output/repository داخل profile.constraints در native intake qualification را دور می‌زد؛۱۳ RED بازتولید، اکنون هر دو ورودی با مقدار سخت‌گیرانه‌تر و حفظ constraints معتبر می‌شوند. single/batch، conflict، invalid، exact proof و zero-send/rows تست شد. گیت161pass/16.89s و runtime635pass/127.29s در native-constraint-fit-final.xml و native-constraint-runtime-final.xml؛ Ruff/links179/0 موفق.
- CMD تازه `python3 scripts/native_cli_acceptance.py --constraint-requirements --controls --handback --simple` exit0، native-cli-052b36244b89. pilot7806bd5c1a7e شکست evaluator: objective echo با token موفقیت اشتباه می‌شد؛ summary/output واقعی سنجیده و regression افزوده شد. synthetic؛ acceptance UNVERIFIED، settlement UNKNOWN؛ هیچ release/replay.
- انتشار9720fefb9995f6f2d0206036c04077e6a3e6070c روی origin/master و tree پاک تأیید؛ CI53167358349 موفق. **عمل بعد:** bounded seam/producer معتبر و مسیرهای مستقل T3؛ گیت تازه نیازسنجی بسته شد، نه PC2–PC7. core/profile/live فقط با مجوز؛ Product Complete:NO؛98% NOT_ESTABLISHED.

## باقی‌مانده واقعی

[وضعیت یکتا](docs/PROJECT_STATUS.md)، [backlog](docs/PRODUCT_COMPLETION_BACKLOG.md)، [تعریف محصول](docs/PRODUCT_DEFINITION.md)، [قرارداد](docs/PRODUCT_CONTRACT.md)، [فهرست](docs/README.md)، [ممیزی فرمول](docs/SCORING_IMPLEMENTATION_AUDIT.md).

- **T1 منتشرشده:** telemetry append-only/error metadata و readiness harness، `cc9391c1d8e8f7a24ddc127d54fab35230de3eba`؛ observation نه exhaustion.
- **T2/PC2–PC4 باز:** bridge/recovery component موجود؛ producer معتبر public whole-attempt settlement و exhaustion متصل نیست. native heartbeat می‌تواند FAILED/ready را قبل از پایان inner worker بدهد حتی بدون Router deadline؛ unknown آزاد نشود. upstream #181146 درخواست ارسال‌شده است نه seam پیاده. انتظار آن نباید intake/inventory/reporting/dependency/install را متوقف کند.
- **T3/PC3–PC5 باز:** مسیر عمومی native اکنون چند AGENTIC Task ترتیبی مستقل را تحویل می‌دهد؛ ONE_SHOT same-route-only bounded access، HYBRID/dependencies، queue/parallel و continuation admission کامل بازند. ctx.llm.complete auxiliary recovery می‌تواند Route عوض کند؛ tool-less child یا max_iterations=1 وان‌شات واقعی نیست. از HTTP loop/private patch به عنوان workaround استفاده نکن.
- **T4/PC6–PC7 باز:** public CMD modes/fallback/dependencies/permission/UNKNOWN کامل، سپس live Skill-only fixture با qualification/capacity جاری، گیت‌های لازم و independent review/publication. خروجی ساده/build سایت جانشین نیست. **Product Complete: NO؛ 98% NOT_ESTABLISHED.**

## اثرهای نامطمئن و fixture

- Run `32cfccce314e36d82d7ea1f1dddecefbcd7d053821962aa0e1beaf5bdab625ff` UNKNOWN؛ بدون reconciliation معتبر replay/settle نشود. CONSUMED صرفاً accounting محلی، نه پایان/هزینه/محتوای بالادست. synthetic success جدید هم hold UNKNOWN دارد. Run قدیمی برای تکمیل accounting تکرار نشود.
- Registry repair تاریخی ۶۶ رکورد/۲۳ Attempt توصیفی است، نه quality score؛ previous tasks:0/5 checklist گفتگو بود. evidence قبلی برای پرکردن registry دوباره benchmark نشود.
- `examples/puzzle-brick` فقط fixture Skill؛ Main/subagent جایگزین حق تکمیل مستقیم ندارد. calculator blank/decimal قبلاً شکست داشت؛ برند/طراحی پذیرفته نشده. نیازهای کامل fixture و chronology در Git زیر محفوظ است. درخواست تازه فقط از Skill با admission جاری؛ digest تحویل با ledger و build/رفتار مستقل مقایسه شود. دستورات pnpm تاریخی PASS نسخه جدید نیستند.

## تاریخچه غیرهنجاری محفوظ

متن کامل پیش از فشرده‌سازی: `git show 3e112550873fe840bf3b88d550a7f165a9c8749f:note.md`؛ chronology قدیمی‌تر `git show 328ad8423290550e0f46e69cb914a7dcf09566f9:note.md` و `git show 30b121f2dab613d1e47d101bdcfeb7475068f71b:note.md`. به‌جای افزودن heading جاری متناقض، همین checkpoint را جایگزین کن. latest HEAD و remote را دوباره بررسی کن، ادعای push از note تاریخی نگیر.