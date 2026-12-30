import type { Metadata } from 'next';
import './globals.css';
import './hud.css';
import './tutorial.css';
import './menu.css';
import './community.css';
import './hud-modals.css';
import './hud-v2.css';

export const metadata: Metadata = {
  title: 'Остров безупречной репутации',
  icons: { icon: '/favicon.svg' },
  description:
    'Стройте островной курорт, управляйте его экономикой и раскрывайте вторую сторону рая.',
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="ru">
      <body>{children}</body>
    </html>
  );
}
