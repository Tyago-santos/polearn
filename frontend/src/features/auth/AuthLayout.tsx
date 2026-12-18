import type { ReactNode } from "react";
import { Languages } from "lucide-react";

export function AuthLayout({ title, subtitle, children }: { title: string; subtitle: string; children: ReactNode }) {
  return (
    <div className="flex min-h-dvh items-center justify-center bg-gradient-to-br from-sky-50 via-white to-emerald-50 px-4 py-4 sm:py-6">
      <div className="w-full max-w-md rounded-3xl border bg-white p-5 shadow-xl sm:p-7">
        <div className="mb-4 flex items-center gap-2 text-2xl font-extrabold text-primary">
          <Languages className="h-7 w-7" /> PoLearn
        </div>
        <h1 className="text-2xl font-extrabold text-slate-900">{title}</h1>
        <p className="mb-4 mt-1 text-sm text-slate-500">{subtitle}</p>
        {children}
      </div>
    </div>
  );
}
