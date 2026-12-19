import { useEffect, useState } from "react";
import {
  Bookmark,
  ArrowUpRight,
  GitCompareArrows,
  Download,
} from "lucide-react";
import { api, percent, type Player } from "./data";

export function Face({ p }: { p: Player }) {
  return (
    <span className="face">
      {p.name
        .split(" ")
        .map((n) => n[0])
        .slice(0, 2)
        .join("")}
      <img
        key={p.player_id}
        alt=""
        referrerPolicy="no-referrer"
        src={p.image_url}
        onError={(e) => (e.currentTarget.hidden = true)}
      />
    </span>
  );
}
const axes = [
  "minutes",
  "apps",
  "assists",
  "average",
  "long_games",
  "goals",
] as const;
const names = [
  "Minutes",
  "Matchs",
  "Passes D.",
  "Min / match",
  "Matchs ≥ 60′",
  "Buts",
];
function RadarChart({ p, rows }: { p: Player; rows: Player[] }) {
  const peers = rows.filter((x) => x.position === p.position);
  const point = (i: number, r: number) => [
    160 + Math.sin((i * Math.PI) / 3) * r,
    113 - Math.cos((i * Math.PI) / 3) * r,
  ];
  const pts = axes.map((key, i) =>
    point(
      i,
      (86 *
        peers.reduce(
          (s, x) => s + (x[key] < p[key] ? 1 : x[key] === p[key] ? 0.5 : 0),
          0,
        )) /
        peers.length,
    ),
  );
  return (
    <svg
      viewBox="0 0 320 226"
      className="w-full max-w-90 mx-auto"
      aria-label="Percentiles au même poste"
    >
      {[1, 0.8, 0.6, 0.4, 0.2].map((r) => (
        <polygon
          key={r}
          points={axes.map((_, i) => point(i, 86 * r)).join(" ")}
          stroke="#dce5eb"
          fill="none"
        />
      ))}
      {axes.map((key, i) => {
        const [x, y] = point(i, 86),
          [a, b] = point(i, i % 3 ? 99 : 104);
        return (
          <g key={key}>
            <line x1={160} y1={113} x2={x} y2={y} stroke="#dde6ec" />
            <text
              x={a}
              y={b + 4}
              fontSize="11"
              fontWeight="550"
              fill="#50637b"
              textAnchor={i % 3 === 0 ? "middle" : i < 3 ? "start" : "end"}
            >
              {names[i]}
            </text>
          </g>
        );
      })}
      <polygon
        points={pts.join(" ")}
        stroke="#00a77a"
        strokeWidth="2.5"
        fill="#08bd8d40"
      />
      {pts.map(([x, y], i) => (
        <circle key={i} cx={x} cy={y} r="4" fill="#009e74" stroke="white">
          <title>
            {names[i]} · {+p[axes[i]].toFixed(1)}
          </title>
        </circle>
      ))}
    </svg>
  );
}
export function Profile({
  p,
  rows,
  saved,
  toggle,
  compare,
  open,
}: {
  p: Player;
  rows: Player[];
  saved: boolean;
  toggle: () => void;
  compare: () => void;
  open: () => void;
}) {
  return (
    <section className="card profile">
      <div className="hero">
        <div className="flex items-center gap-3">
          <Face p={p} />
          <div className="flex-1">
            <h2>{p.name}</h2>
            <div>{p.latest_club ?? p.club}</div>
          </div>
          <button
            aria-label="Favori du profil"
            aria-pressed={saved}
            onClick={toggle}
          >
            <Bookmark fill={saved ? "currentColor" : "none"} />
          </button>
        </div>
        <div className="mt-5 flex gap-2 items-center">
          <span>{p.position}</span> · {p.age_today ?? p.age} ans ·{" "}
          {p.latest_club ? (p.latest_league ?? "—") : p.league}
        </div>
      </div>
      <div className="p-5">
        <details className="text-sm text-slate-600 mb-3">
          <summary className="cursor-pointer">
            Club et transferts ·{" "}
            {p.club_date?.split("-").reverse().join("/") ?? "Historique"}
          </summary>
          <ClubInfo p={p} />
        </details>
        <div className="flex justify-between items-center">
          <strong>Score AI</strong>
          <b className="text-2xl text-emerald-700">{percent(p.probability)}</b>
        </div>
        <div className="track">
          <div style={{ width: p.probability * 100 + "%" }} />
        </div>
        <div className="flex justify-between my-5 text-center">
          {[
            [p.minutes, "Minutes"],
            [p.apps, "Matchs"],
            [p.goals, "Buts"],
            [p.assists, "Passes D."],
          ].map(([v, k]) => (
            <div key={k}>
              <b className="block text-lg">{v}</b>
              <small>{k}</small>
            </div>
          ))}
        </div>
        <h3 className="border-t border-slate-200 pt-4 mb-3">
          Profil de performance
        </h3>
        <RadarChart p={p} rows={rows} />
        <small className="block text-center mb-4">
          Percentiles parmi les jeunes du même poste
        </small>
        <button className="primary w-full" onClick={open}>
          Rapport de scouting <ArrowUpRight />
        </button>
        <button className="outlineBtn mt-2 w-full" onClick={compare}>
          <GitCompareArrows /> Comparer
        </button>
      </div>
    </section>
  );
}
const labels: Record<string, string> = {
  age: "Âge",
  minutes: "Minutes",
  apps: "Matchs",
  average: "Minutes / match",
  goals: "Buts",
  assists: "Passes décisives",
  recent: "Minutes de mars à juin",
  long_games: "Matchs ≥ 60 minutes",
};
type Result = { probability: number; contributions: Record<string, number> };
function ResultView({ result }: { result: Result }) {
  return (
    <>
      <h2 className="my-4">Score AI · {percent(result.probability)}</h2>
      <p>
        Estimation de la probabilité de jouer au moins 1 500 minutes en 2027/28
        dans les huit championnats suivis.
      </p>
      <h3 className="my-4">Contributions au score</h3>
      {Object.entries(result.contributions)
        .sort((a, b) => Math.abs(b[1]) - Math.abs(a[1]))
        .map(([k, v]) => (
          <div key={k} className="py-1 flex justify-between">
            {labels[k]}
            <b className={v > 0 ? "text-emerald-700" : "text-rose-600"}>
              {v > 0 ? "+" : ""}
              {v.toFixed(3)}
            </b>
          </div>
        ))}
      <small>
        Effets en log-odds par rapport à la référence du modèle. Ces
        associations ne prouvent pas de causalité.
      </small>
    </>
  );
}
function ClubInfo({ p }: { p: Player }) {
  return (
    <div className="py-2 leading-6">
      <div>
        Dernier club connu · {p.latest_club ?? "—"}{" "}
        {p.confirmation && (
          <a
            className="underline text-emerald-700"
            href={p.confirmation}
            target="_blank"
            rel="noreferrer"
          >
            Source officielle
          </a>
        )}
      </div>
      <div>
        Valeur publiée ·{" "}
        {p.market ? (p.market / 1e6).toLocaleString("fr") + " M€" : "—"}
      </div>
      <div>
        Saison analysée · {p.club} · {p.age} ans
      </div>
      {p.moves?.map(([when, from, to], i) => (
        <div key={i} className="border-t border-slate-100">
          {when.split("-").reverse().join("/")} · {from} → {to}
        </div>
      ))}
    </div>
  );
}
export function Report({ p }: { p: Player }) {
  const [result, set] = useState<Result>(),
    [error, fail] = useState("");
  useEffect(() => {
    api<Result>("players/" + p.player_id + "/explanation")
      .then(set)
      .catch((e) => fail(e.message));
  }, [p]);
  return (
    <>
      <h2>{p.name}</h2>
      {p.position} · {p.age_today ?? p.age} ans
      <ClubInfo p={p} />
      <p className="my-4">
        {p.minutes} minutes en {p.apps} matchs dont {p.long_games} d’au moins
        une heure. {p.recent} minutes entre mars et juin. {p.goals} buts et{" "}
        {p.assists} passes décisives. Valeur de la saison analysée{" "}
        {p.value ?? "—"} M€.
      </p>
      {result ? (
        <>
          <ResultView result={result} />
          <button
            className="primary mt-5 print:hidden"
            onClick={() => window.print()}
          >
            <Download /> Imprimer / PDF
          </button>
        </>
      ) : (
        error || "Calcul en cours…"
      )}
    </>
  );
}
export function Simulation({ p }: { p: Player }) {
  const [result, set] = useState<Result>(),
    [error, fail] = useState("");
  return (
    <form
      className="card p-6 max-w-2xl"
      onChange={() => set(undefined)}
      onSubmit={async (e) => {
        e.preventDefault();
        fail("");
        set(undefined);
        try {
          set(
            await api<Result>(
              "predict",
              Object.fromEntries(
                [...new FormData(e.currentTarget)].map(([k, v]) => [
                  k,
                  Number(v),
                ]),
              ),
            ),
          );
        } catch (e) {
          fail(String(e));
        }
      }}
    >
      <p>
        Profil modifiable inspiré de {p.name}. De 18 à 21 ans et de 270 à 1 499
        minutes.
      </p>
      <div className="grid sm:grid-cols-2 gap-4 my-5">
        {Object.keys(labels)
          .filter((k) => k !== "average")
          .map((k) => (
            <label key={k}>
              {labels[k]}
              <input
                className="w-full"
                type="number"
                min="0"
                name={k}
                required
                defaultValue={String(p[k as keyof Player])}
              />
            </label>
          ))}
      </div>
      <button className="primary">Simuler</button>
      {error}
      {result && <ResultView result={result} />}
    </form>
  );
}
