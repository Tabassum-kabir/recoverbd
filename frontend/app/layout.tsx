import type { Metadata, Viewport } from "next";
import "./globals.css";
import Providers from "./providers";

export const metadata: Metadata = {
  title: {
    default: "RecoverBD – AI-Powered Lost & Found Platform",
    template: "%s | RecoverBD",
  },
  description:
    "Bangladesh's most intelligent lost and found platform. Report lost items, find matches using AI, and recover what matters most.",
  keywords: ["lost and found", "Bangladesh", "AI", "recover", "missing items"],
  authors: [{ name: "RecoverBD Team" }],
  openGraph: {
    type: "website",
    locale: "en_US",
    url: "https://recoverbd.com",
    siteName: "RecoverBD",
    title: "RecoverBD – AI-Powered Lost & Found Platform",
    description: "Bangladesh's most intelligent lost and found platform.",
  },
};

export const viewport: Viewport = {
  width: "device-width",
  initialScale: 1,
  themeColor: "#2563eb",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en" suppressHydrationWarning>
      <head>
        <link rel="preconnect" href="https://fonts.googleapis.com" />
        <link
          rel="preconnect"
          href="https://fonts.gstatic.com"
          crossOrigin="anonymous"
        />
        <link
          href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap"
          rel="stylesheet"
        />
      </head>
      <body className="min-h-screen bg-gray-50 font-sans antialiased">
        <Providers>{children}</Providers>
      </body>
    </html>
  );
}
