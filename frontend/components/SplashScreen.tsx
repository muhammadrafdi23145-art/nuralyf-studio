"use client";

import { useEffect, useState } from "react";

export default function SplashScreen({
  children,
}: {
  children: React.ReactNode;
}) {
  const [visible, setVisible] = useState(true);
  const [fading, setFading] = useState(false);

  useEffect(() => {
    const hasPlayed = sessionStorage.getItem("nuralyf_splash_played");
    if (hasPlayed) {
      setVisible(false);
      return;
    }

    const fadeTimer = setTimeout(() => {
      setFading(true);
    }, 2400); // Bisa diubah ke 2500 jika ingin lebih cepat

    const endTimer = setTimeout(() => {
      setVisible(false);
      sessionStorage.setItem("nuralyf_splash_played", "true");
    }, 3000); // Bisa diubah ke 3000 jika ingin lebih cepat

    return () => {
      clearTimeout(fadeTimer);
      clearTimeout(endTimer);
    };
  }, []);

  return (
    <>
      {visible && (
        <div
          className={`fixed inset-0 z-[9999] flex items-center justify-center bg-[#131314] transition-opacity duration-500 ${
            fading ? "opacity-0 pointer-events-none" : "opacity-100"
          }`}
        >
          {/* Glow di belakang logo yang ikut diperbesar */}
          <div className="relative flex items-center justify-center">
            <div className="absolute h-64 w-64 rounded-full bg-sky-500/20 blur-3xl animate-pulse" />
            <div className="relative h-44 w-44 sm:h-52 sm:w-52 flex items-center justify-center animate-nuralyf-float">
              <img
                src="/logo.png"
                alt="Nuralyf Studio"
                className="h-full w-full object-contain drop-shadow-[0_0_35px_rgba(56,189,248,0.4)]"
              />
            </div>
          </div>
        </div>
      )}
      {children}
    </>
  );
}