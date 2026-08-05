import type { Metadata } from "next";
import { Cormorant_Garamond, Space_Grotesk } from "next/font/google";
import DotBackground from "@/components/background/dot-background";
import "./globals.css";

const spaceGrotesk = Space_Grotesk({
  variable: "--font-space-grotesk",
  subsets: ["latin"],
});

const cormorant = Cormorant_Garamond({
  variable: "--font-cormorant",
  subsets: ["latin"],
  weight: ["400", "500"],
  style: ["normal", "italic"],
});

export const metadata: Metadata = {
  title: "AXIOM — Plan your next software project with AI",
  description:
    "AXIOM transforms a project idea into a complete development plan — research, datasets, roadmap, and architecture — through coordinated AI agents.",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html
      lang="en"
      className={`${spaceGrotesk.variable} ${cormorant.variable} antialiased`}
    >
      <body>
        <DotBackground />
        {children}
      </body>
    </html>
  );
}
