import "./globals.css";

/**
 * Minimal root layout — does not render <html> or <body> to allow each
 * locale sub-layout to set lang={locale} on the <html> element.
 *
 * Fonts, metadata, and theme are configured in app/[locale]/layout.tsx.
 */
export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return children;
}
