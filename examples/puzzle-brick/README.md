# آجر پازلی — محمدپویا عیوضخانی

Windows PowerShell, Node 22 and pnpm 10. From this directory:

```powershell
pnpm.cmd install --ignore-scripts
pnpm.cmd dev
```

Open http://localhost:3000. To check a production build, stop dev and run:

```powershell
pnpm.cmd build
pnpm.cmd start -H 127.0.0.1 -p 3174
```

In another PowerShell in this directory, run `pnpm.cmd test` (requires installed Chrome). Set `SHOTS` to an existing directory for full-page captures. Tests cover Persian SSR content, layout, navigation, structured data, the schematic and questions.

**Publishing:** Before building, set `SITE_URL` to the real public HTTPS origin (no path) in the build environment. Without it the preview is intentionally noindex and omits the canonical. Use the same variable for the canonical test. Serve the landing at `/`, redirect alternate hosts to that origin and verify indexing in Search Console. Ranking is not guaranteed. The schematic is conceptual, not a technical specification.

## سیستم طراحی

### توکن‌های CSS

| توکن | مقدار | کاربرد |
|---|---|---|
| `--paper` | `#f6f2e9` | پس‌زمینه صفحه |
| `--ink` | `#28231c` | متن اصلی |
| `--rust` | `#a33619` | رنگ تأکیدی، پیوندها |
| `--line` | `#cec4b4` | خطوط جداکننده |
| `--focus` | `#137066` | حاشیهٔ فوکوس |
| `--pressed` | `#772914` | حالت فشرده دکمه |
| `--edge` | `max(6vw,(100vw - 1250px)/2)` | حاشیهٔ کناری واکنش‌گرا |

### فاصله‌ها

| توکن | مقدار |
|---|---|
| `--space-sm` | `14px` |
| `--space-md` | `24px` |
| `--space-lg` | `32px` |
| `--space-xl` | `52px` |
| `--space-2xl` | `105px` |

### تایپوگرافی

| توکن | مقدار |
|---|---|
| `--type-xs` | `14px` |
| `--type-sm` | `16px` |
| `--type-base` | `18px` |
| `--type-h3` | `clamp(21px,2vw,30px)` |
| `--type-h2` | `clamp(30px,3.5vw,54px)` |
| `--type-h1` | `clamp(62px,8.6vw,125px)` |
| `--lh-tight` | `1.45` |
| `--lh-base` | `2` |
| `--weight-bold` | `700` |
| `--weight-xbold` | `850` |
| `--weight-black` | `900` |

### کامپوننت‌ها

- **header**: نوار ناوبری با پیوندهای داخلی، ارتفاع هدف `44px`
- **nav**: پیوندهای با حداقل عرض `44px`، تراز مرکزی
- **Assembly**: طرح شماتیک تعاملی با دکمهٔ جا زدن/جدا کردن رج‌ها
- **details/summary**: پرسش‌های متداول با نشانگر `+`/`−`
- **button**: حداقل ارتفاع `46px`، حالت فشرده با `aria-pressed`
- **a.link**: پیوند با خط زیرین دوتایی

### حالت‌ها

| حالت | استایل |
|---|---|
| `:hover` | رنگ `--rust`، خط زیرین با offset `6px` |
| `:focus-visible` | outline `3px` با رنگ `--focus`، offset `4px` |
| `[aria-pressed='true']` | پس‌زمینه `--pressed` |
| `prefers-reduced-motion` | حذف transition از `.air` و `.joined` |

### موتیف آجر نامتقارن

الگوی بند آجر با گرادینت مورب `45deg` در `figure::before` نمایش داده می‌شود. فاصلهٔ تکرار `34px` (دو واحد `17px`) برای القای چیدمان نیم‌رج استفاده شده است. این موتیف مفهومی است و ابعاد واقعی را نشان نمی‌دهد.

### واکنش‌گرایی

- عرض‌های تست: `320`, `360`, `768`, `820`, `1440`
- نقطهٔ شکست `800px`: ستون‌های تک‌ستونه، حذف `<br>` در h2
- نقطهٔ شکست `490px`: هدر بلوکی، ناوبری زیر نام
