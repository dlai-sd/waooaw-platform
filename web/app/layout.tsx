import type { Metadata, Viewport } from 'next';
import {
  Noto_Nastaliq_Urdu,
  Noto_Sans,
  Noto_Sans_Bengali,
  Noto_Sans_Devanagari,
  Noto_Sans_Gujarati,
  Noto_Sans_Gurmukhi,
  Noto_Sans_Kannada,
  Noto_Sans_Malayalam,
  Noto_Sans_Tamil,
  Noto_Sans_Telugu,
} from 'next/font/google';
import { cookies } from 'next/headers';
import type { ReactNode } from 'react';
import '@/config/public-config';
import { siteConfig } from '@/config/site';
import { OfflineNotice } from '@/components/shell/OfflineNotice';
import { AuthJourney } from '@/components/auth/AuthJourney';
import { AuthSessionProvider } from '@/components/auth/AuthSessionProvider';
import { directionForLocale, resolveLocale, resolveTheme } from '@/lib/preferences';
import { homeDescription, homeTitle, shareImage, verificationMetadata } from '@/lib/public-seo';
import './globals.css';
import './native-notice.css';

// Implements: architecture/reference/ux/hybrid-application-shell.md §Server and Client Rendering Rules
// Constitutional basis: C-042 (Vocabulary Mandate), C-059 (Implementation Traceability)

const notoSans = Noto_Sans({ subsets: ['latin'], variable: '--font-sans', display: 'swap' });
const notoUrdu = Noto_Nastaliq_Urdu({ subsets: ['arabic'], variable: '--font-urdu', display: 'swap', preload: false });
const notoDevanagari = Noto_Sans_Devanagari({
  subsets: ['devanagari'],
  variable: '--font-devanagari',
  display: 'swap',
  preload: false,
});
const notoTamil = Noto_Sans_Tamil({ subsets: ['tamil'], variable: '--font-tamil', display: 'swap', preload: false });
const notoTelugu = Noto_Sans_Telugu({
  subsets: ['telugu'],
  variable: '--font-telugu',
  display: 'swap',
  preload: false,
});
const notoKannada = Noto_Sans_Kannada({
  subsets: ['kannada'],
  variable: '--font-kannada',
  display: 'swap',
  preload: false,
});
const notoGujarati = Noto_Sans_Gujarati({
  subsets: ['gujarati'],
  variable: '--font-gujarati',
  display: 'swap',
  preload: false,
});
const notoBengali = Noto_Sans_Bengali({
  subsets: ['bengali'],
  variable: '--font-bengali',
  display: 'swap',
  preload: false,
});
const notoMalayalam = Noto_Sans_Malayalam({
  subsets: ['malayalam'],
  variable: '--font-malayalam',
  display: 'swap',
  preload: false,
});
const notoGurmukhi = Noto_Sans_Gurmukhi({
  subsets: ['gurmukhi'],
  variable: '--font-gurmukhi',
  display: 'swap',
  preload: false,
});

const fontVariables = [
  notoSans,
  notoUrdu,
  notoDevanagari,
  notoTamil,
  notoTelugu,
  notoKannada,
  notoGujarati,
  notoBengali,
  notoMalayalam,
  notoGurmukhi,
]
  .map((font) => font.variable)
  .join(' ');

export const metadata: Metadata = {
  metadataBase: new URL(siteConfig.canonicalOrigin),
  title: { default: homeTitle, template: '%s' },
  description: homeDescription,
  manifest: '/manifest.webmanifest',
  alternates: { canonical: '/' },
  icons: {
    icon: [
      { url: '/icons/icon-32.png', sizes: '32x32', type: 'image/png' },
      { url: '/icons/icon-192.png', sizes: '192x192', type: 'image/png' },
    ],
    apple: [{ url: '/icons/apple-touch-icon.png', sizes: '180x180', type: 'image/png' }],
  },
  verification: verificationMetadata(),
  openGraph: {
    title: 'WAOOAW',
    description: homeDescription,
    url: '/',
    siteName: 'WAOOAW',
    type: 'website',
    images: [shareImage],
  },
  twitter: { card: 'summary_large_image', title: 'WAOOAW', description: homeDescription, images: [shareImage.url] },
};

export const viewport: Viewport = { themeColor: '#1e3352', width: 'device-width', initialScale: 1 };

export default async function RootLayout({
  authModal,
  children,
}: Readonly<{ authModal: ReactNode; children: ReactNode }>) {
  const cookieStore = await cookies();
  const locale = resolveLocale(cookieStore.get('waooaw-locale')?.value);
  const theme = resolveTheme(cookieStore.get('waooaw-theme')?.value);

  return (
    <html
      className={fontVariables}
      data-theme={theme}
      dir={directionForLocale(locale)}
      lang={locale}
      suppressHydrationWarning
    >
      <body>
        <AuthSessionProvider>
          <OfflineNotice />
          <AuthJourney>
            {children}
            {authModal}
          </AuthJourney>
        </AuthSessionProvider>
      </body>
    </html>
  );
}
