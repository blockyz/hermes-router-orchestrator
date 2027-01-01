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

## checkpoint جاری — lineage و Task reporting منتشر؛ CI هر دو موفق

- بسته مستقل بعدی PC5b: native_history اکنون فیلتر دقیق AND روی job/task/route/provider/model دارد؛ برای دیدن همه Attemptهای یک Task بدون alias، write یا model call. ۵ RED واقعی، سپس 106/31.09s و Ruff موفق؛ assertion هر دو installer برای فیلترها افزوده شد و گیت نهایی **111 passed/30.37s**، Ruff و links موفق است؛ `data/verification/native-history-filters-final.xml`. فایل‌ها: MI worker/Skill، تست جدید filters، تست installed history و status. بسته filters در `ab1657ecb579f352691ac2c3f509f8c8de75f8f6` push و remote برابر/tree تمیز تأیید شد؛ CI [53141872748](https://github.com/blockyz/hermes-router-orchestrator/actions/runs/53141872748) با watch exit0 موفق. این ثبت فقط checkpoint پس از انتشار است. ادامهٔ امن: PC5c را از گیت‌های نصب موجود برای نیاز واقعی بعدی trace کن؛ mode/dependency همچنان به native seam معتبر نیاز دارد، نه wrapper engine. public receipt/exhaustion producer و ONE_SHOT same-route-only بازند؛ UNKNOWN قبلی دست‌نخورده.
- ادامه از `345ff49f9250953fe11dcfe82fcafd845ee764e0`، master/tree تمیز و remote برابر تأیید شد. بسته PC5b lineage: predecessor_correlation و attempt_reason صریح، کنترل اتمیک predecessor/قرارداد/settlement پیش از launch؛ legacy null/UNKNOWN بدون استنتاج از نام. ۲ RED واقعی سپس رفع؛ combined gate **172 passed/41.99s**، Ruff موفق، `data/verification/native-lineage-final.xml`. CMD تازه `native-cli-1028734c79f7` exit0؛ بدون live یا تغییر profile/core. مسیرها: native_bridge/runtime، تست lineage، MI Skill و status. publication انجام شد: `23a28227cb33a2a89827ceef9b3f73e05aa8a053` push و remote برابر/tree تمیز تأیید شد؛ CI [53141261020](https://github.com/blockyz/hermes-router-orchestrator/actions/runs/53141261020) با watch exit0 موفق است. publication gate33/15.08s و migration58/14.67s نیز موفق؛ این ثبت فقط checkpoint بعدی است. قدم بعدی: ادامه مستقل PC5b گزارش Task/Attempt و PC5c نصب، نه بازاجرای Run قدیمی یا ساخت receipt. PC2–PC7 باز و Product Complete: NO.
- provenance تاریخی: `7e14febaa1cdaa84e8a7aabec86e75d42641a13e` منتشر و CI موفق؛ جزئیات در `git show 345ff49:note.md`. state.md ایجاد نشد.
- ادامه مستقل PC5b: history اکنون duration_seconds با status/source دارد؛ فقط اختلاف ساعت ثبت‌شده ESTIMATED است، نه latency واقعی provider/accepted-result یا settlement. clock ناقص/عقب‌رفته/overflow → UNKNOWN؛ timestamp نامعتبر/nonfinite فقط در projection null می‌شود، DB دست‌نخورده می‌ماند. ۸ RED missing-field و سپس ۲ RED strict-JSON واقعاً دیده و رفع شد.
- گیت نهایی `data/verification/native-duration-final.xml`: **158 passed/21.63s**، Ruff موفق. worker fresh-process و هر دو installer layout شامل‌اند. CMD تازه `python3 scripts/native_cli_acceptance.py --review --controls --requirements` exit0؛ `native-cli-3fcd59ef1558`: default10/10 14.477s، review12/12 9.197s، fit13/13 10.141s، missing-proof9/9 8.836s، API9/9 0.602s. result.json در parent خوانده شد: همه ۵۳ check true. synthetic only، acceptance UNVERIFIED/settlement UNKNOWN/live NOT_TESTED.
- تغییرها: native_bridge.py، tests/test_native_history_duration.py، تست worker نصب‌شده، راهنمای canonical MI و PROJECT_STATUS. فرمول scoring/Bible و permission/retry/dispatch تغییر نکرد. قدم publication انجام شد: `1a51a09802fbdd416a26aa81446dfe8578bdf5ea` push و remote SHA برابر/tree تمیز تأیید شد؛ CI [53137492905](https://github.com/blockyz/hermes-router-orchestrator/actions/runs/53137492905) با watch exit0 موفق است. این ثبت بعدی فقط checkpoint است. قدم تاریخی آن checkpoint: PC5b lineage؛ increment جاری بالا آن را پیش برده است، بدون receipt یا replay. ONE_SHOT/HYBRID، receipts، dependencies/queue/parallel و پذیرش کامل بازند.


- upstream #181146 با gh خوانده شد: OPEN، پاسخ جدید maintainer ندارد؛ seam جدید یا اجازهٔ activation نیست. PC2–PC7 و Product Complete همچنان باز؛ 98% NOT_ESTABLISHED.

### qualification قبلی — منتشرشده

- کد `51f8764eb43f7a9138b1c516c00d4072d0dd082b` و checkpoint `70e65fc2224836560c478d93aa5c96eb4eec0f2c` منتشرند؛ CI هر دو موفق. exact Route proof و atomic claim در native/legacy، fit conversion و subclass repair محفوظ است؛ فرمول scoring تغییر نکرد. جزئیات در [گزارش](docs/ROUTE_REQUIREMENT_EVIDENCE.md) و `git show 70e65fc:note.md`.
- گیت retained `route-requirements-final-stable.xml`: 1347 testcase یکتا +3 subtest، صفر failure، XML309.923s؛ CMD `native-cli-27dc7bb19f3c` default/review/history موفق. گیت parent publication84/14.90s و parity49/49+Skill تأیید شد. این affected gate است نه full/formal/live.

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