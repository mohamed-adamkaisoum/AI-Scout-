import { useState } from "react";
import { Radar, LockKeyhole, ArrowRight } from "lucide-react";

export type Session = { username: string | null; favorites: number[] };
export async function auth(endpoint: string, body?: object) {
  const response = await fetch(
    "/auth/" + endpoint,
    body
      ? {
          method: "POST",
          headers: { "Content-Type": "application/json", "X-Scout": "1" },
          body: JSON.stringify(body),
        }
      : { cache: "no-store" },
  );
  if (response.status === 401 && endpoint !== "login") location.reload();
  if (!response.ok)
    throw Error(
      response.status === 429
        ? "Trop de tentatives. Réessayez dans dix minutes."
        : response.status === 401
          ? "Identifiant ou mot de passe incorrect."
          : "Service indisponible. Réessayez.",
    );
  return response.json();
}

export function Login() {
  const [error, fail] = useState(""),
    [busy, set] = useState(false);
  return (
    <div
      className="min-h-dvh grid place-items-center p-5"
      style={{
        background:
          "radial-gradient(ellipse at top right,#126c68,transparent 60%),#102642",
      }}
    >
      <form
        className="card w-full max-w-md p-9"
        onSubmit={async (e) => {
          e.preventDefault();
          set(true);
          fail("");
          try {
            await auth(
              "login",
              Object.fromEntries(new FormData(e.currentTarget)),
            );
            const session = await auth("me");
            if (!session.username)
              throw Error(
                "Les cookies sécurisés sont requis. Ouvrez le lien HTTPS ou localhost.",
              );
            location.reload();
          } catch (err) {
            fail((err as Error).message);
            set(false);
          }
        }}
      >
        <div className="brand !pl-0">
          <Radar />
          AI Scout
        </div>
        <h1 className="mt-8">Espace recruteur</h1>
        <p className="text-slate-500 mt-2 mb-6">
          Connectez-vous pour retrouver vos joueurs et vos analyses.
        </p>
        <label className="block font-medium">
          Identifiant
          <input
            className="block w-full mt-2 mb-5"
            name="username"
            autoComplete="username"
            maxLength={64}
            required
          />
        </label>
        <label className="block font-medium">
          Mot de passe
          <input
            className="block w-full mt-2 mb-5"
            name="password"
            type="password"
            autoComplete="current-password"
            maxLength={256}
            required
          />
        </label>
        {error && (
          <p role="alert" className="text-rose-700 mb-3">
            {error}
          </p>
        )}
        <button className="primary w-full" disabled={busy}>
          {busy ? "Connexion…" : "Se connecter"}
          <ArrowRight />
        </button>
        <p className="flex items-center gap-2 mt-6 text-xs text-slate-500">
          <LockKeyhole />
          Accès réservé aux comptes créés par votre administrateur.
        </p>
      </form>
    </div>
  );
}
