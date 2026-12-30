import '@fontsource-variable/vazirmatn';
import './style.css';

const title = 'آجر پازلی | راهنمای انتخاب و ساخت دیوار با محمدپویا عیوضخانی';
const description = 'آجر پازلی چطور در رج بعدی جا می‌گیرد؟ نمایش اتصال، نکات اجرای دیوار، برآورد تعداد و مقایسه هزینه هر متر مربع با محمدپویا عیوضخانی.';
const origin = process.env.SITE_URL ? new URL(process.env.SITE_URL) : null;
if (origin && (origin.protocol !== 'https:' || origin.href !== origin.origin + '/')) {
  throw new Error('SITE_URL must be the public HTTPS origin');
}
export const metadata = {
  title, description,
  alternates: origin ? {canonical: origin.href} : undefined,
  robots: {index: Boolean(origin), follow: true},
  openGraph: {title, description, type:'website', locale:'fa_IR', url: origin?.href},
};

export default function Layout({children}) {
  return <html lang="fa" dir="rtl"><body>{children}</body></html>;
}
