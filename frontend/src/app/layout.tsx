import type { Metadata } from "next";
import Navbar from "@/components/layout/Navbar";
import Footer from "@/components/layout/Footer";
import { AuthProvider } from "@/components/auth/AuthProvider";
import AuthGate from "@/components/auth/AuthGate";
import "./globals.css";

export const metadata: Metadata = {
  title: "PathForge AI",
  description: "Trouvez votre voie, une étape à la fois.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="fr">
      <body
        style={{
          "--a": "#6a4fe0",
          "--b": "#eae5ff",
          "--c": "#f4f1ff",
          "--bg": "#faf8ff",
        } as React.CSSProperties}
      >
        <AuthProvider>
          <AuthGate>
            <Navbar />
            <main id="page">{children}</main>
            <Footer />
          </AuthGate>
        </AuthProvider>
      </body>
    </html>
  );
}
