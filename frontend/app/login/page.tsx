"use client";

import { signIn } from "next-auth/react";
import { ShieldCheck } from "lucide-react";

export default function LoginPage() {
  return (
    <div className="min-h-screen bg-[#131314] text-[#e3e3e3] flex items-center justify-center p-4">
      <div className="w-full max-w-sm rounded-3xl bg-[#1e1f20] border border-white/10 p-8 text-center space-y-6 shadow-2xl">
        <div className="inline-flex h-14 w-14 rounded-2xl bg-sky-500/10 border border-sky-500/20 items-center justify-center p-2">
          <img
            src="/logo.png"
            alt="Nuralyf Studio"
            className="h-full w-full object-contain"
          />
        </div>

        <div className="space-y-1.5">
          <h1 className="text-xl font-semibold tracking-tight text-white">
            Nuralyf Studio
          </h1>
          <p className="text-xs text-zinc-400 leading-relaxed">
            Masuk dengan akun Google untuk mengakses Nuralyf Studio.
          </p>
        </div>

        <button
          onClick={() => signIn("google", { callbackUrl: "/" })}
          className="w-full flex items-center justify-center gap-3 py-3 px-4 rounded-full bg-white hover:bg-zinc-200 text-[#131314] text-sm font-medium transition cursor-pointer"
        >
          <svg className="h-4 w-4" viewBox="0 0 24 24">
            <path
              fill="#4285F4"
              d="M23.745 12.27c0-.7-.06-1.4-.19-2.07H12v4.51h6.6c-.29 1.52-1.14 2.82-2.4 3.68v3.05h3.88c2.27-2.09 3.665-5.17 3.665-9.17z"
            />
            <path
              fill="#34A853"
              d="M12 24c3.24 0 5.95-1.08 7.93-2.91l-3.88-3.05c-1.08.72-2.45 1.16-4.05 1.16-3.12 0-5.77-2.11-6.72-4.96H1.29v3.14C3.26 21.3 7.31 24 12 24z"
            />
            <path
              fill="#FBBC05"
              d="M5.28 14.24c-.24-.72-.38-1.49-.38-2.24s.14-1.52.38-2.24V6.62H1.29C.47 8.24 0 10.06 0 12s.47 3.76 1.29 5.38l3.99-3.14z"
            />
            <path
              fill="#EA4335"
              d="M12 4.75c1.77 0 3.35.61 4.6 1.8l3.42-3.42C17.95 1.19 15.24 0 12 0 7.31 0 3.26 2.7 1.29 6.62l3.99 3.14c.95-2.85 3.6-4.96 6.72-4.96z"
            />
          </svg>
          Lanjutkan dengan Google
        </button>

        <div className="flex items-center justify-center gap-1.5 text-[11px] text-zinc-500">
          <ShieldCheck className="h-3.5 w-3.5 text-emerald-400" />
          <span>Dilindungi autentikasi Google OAuth 2.0</span>
        </div>
      </div>
    </div>
  );
}