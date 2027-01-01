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
- baseline قبلی ddccda0؛ این increment از5215594/master با normal profile/core/credential/live دست‌نخورده ادامه یافت.
- قابلیت موجود: چند AGENTIC مستقل ترتیبی، Scheduler هر Task و SQLite؛ dependency بدون managed_ready بلوکه، خطای Task بعدی خروجی قبلی را حفظ می‌کند. گیت قبلی592/97.06s و native-cli-facc93f4a8e8 در Git5215594:note.md؛ نه live، نه settlement.
- native A/B: A503×3 → Bsuccess → Main/CLI؛ B واقعی Scheduler ناسازگار را صفر-send رد کرد ولی chain static و admission تازه نیست. شواهد `scheduler-delegation-experiment-e3b324414e71`؛ جزئیات A/deny-B در Git5215594:note.md. middleware همه sendها را نمی‌بیند و api_calls شکست‌های A را حذف می‌کند.
- bounded `bounded-experiment-a37301e7f847`: A-only/empty fallback → A503×3 سپس Main؛ isolation رد شد. بدون روش جدید تکرار نشود؛ ONE_SHOT/HYBRID accepted نیست.
- continuity و natural intake منتشرشده5215594: AGENTS کامل10222char بدون truncation در loader تازه؛ natural slash/simple/multi CMD موفق؛ جزئیات و gate532 در `git show c080f61:note.md`. E2E05 read_file واقعی کنترل‌شده `native-tool-5957c2c479b2`؛ نه live/settled. bounded proposal صرفاً AST/refusal، same_route_only در API نیست؛ stream retry parity ندارد. شواهد `native-bounded-compatibility.json` exit2. کد c080f61 به origin/master push و CI53160780451 موفق.
- handback پیاده: public handler پیشنهاد به session اصلی با objective/contract حفظ‌شده؛ ready فقط no-qualified-specialist واقعاً unsent و صفر سابقه همان Job؛ ظرفیت/binding/UNKNOWN/ledger نامعلوم ready:false. هیچ dispatch/admission/replay grant یا child هم‌مدل نیست. accepted prior outputs حفظ؛ سابقه هر Attempt فعلاً محافظه‌کارانه handback را می‌بندد.
- child gate563/132.80s، `native-main-handback-final.xml` موفق؛ parent CMD `native-cli-d252d5ff82ed` با `python3 scripts/native_cli_acceptance.py --natural --handback --simple --controls` exit0: proposal ready/target اصلی/contract ثابت/صفر child و rows جدید، simple و UNKNOWN controls موفق. همه synthetic؛ اجرای خودکار کار توسط Main یا recovery پس از شکست اثبات نیست. parent گیت نهایی40pass/4.73s، main-handback-harness-final.xml؛ Ruff/links179/0 موفق. note-size repair شد؛ انتشار pending.
- **عمل بعد:** گیت focused/harness/docs و publication، سپس ادامه qualified recovery/acceptance producer و bounded public seam. ONE_SHOT/HYBRID BLOCKED؛ proposal inference نیست. core/profile/live بدون مجوز تغییر نکند؛ UNKNOWN replay/settle نشود.
- chronology کامل قبلی: `git show ddccda00bb32e46529344e3d64f505e7da976dbd:note.md`؛ scoring/Bible بدون تغییر. Product Complete:NO؛ 98% NOT_ESTABLISHED.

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