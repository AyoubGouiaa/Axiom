import type { Metadata } from "next";
import AuthPage from "@/components/auth/auth-page";
import DotBackground from "@/components/background/dot-background";

export const metadata: Metadata = {
  title: "Sign in — AXIOM",
  description:
    "Sign in to AXIOM or create an account to start building your AI-powered engineering plans.",
};

export default function AuthPageRoute() {
  return (
    <>
      <DotBackground />
      <AuthPage />
    </>
  );
}
