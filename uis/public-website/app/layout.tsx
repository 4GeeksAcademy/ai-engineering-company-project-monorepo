import React from 'react';
import './globals.css';

export const metadata = {
  title: 'HealthCore | Healthcare that fits your life',
  description: 'Healthcare that fits your life. Find HealthCore clinics and request an appointment in English or Spanish.',
  openGraph: {
    type: 'website',
    title: 'HealthCore | Healthcare that fits your life',
    description: '6 outpatient clinics across the US offering same-day appointments, extended hours, and bilingual care.',
    url: 'https://www.healthcore.com',
  },
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <head>
        <meta charSet="utf-8" />
        <meta name="viewport" content="width=device-width, initial-scale=1" />
        <meta name="theme-color" content="#f5f7f2" />
        <link rel="preconnect" href="https://fonts.googleapis.com" />
        <link rel="preconnect" href="https://fonts.gstatic.com" crossOrigin="anonymous" />
        <link rel="preconnect" href="https://images.unsplash.com" crossOrigin="anonymous" />
        <link
          href="https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Fraunces:opsz,wght@9..144,500;9..144,600&display=swap"
          rel="stylesheet"
        />
      </head>
      <body>{children}</body>
    </html>
  );
}
