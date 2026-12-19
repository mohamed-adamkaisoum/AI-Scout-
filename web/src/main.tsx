import { useState, useEffect } from "react";
import { createRoot } from "react-dom/client";
import { auth, Login, type Session } from "./Auth";
import {
  Radar,
  Gem,
  Bookmark,
  GitCompareArrows,
  Users,
  Shield,
  FlaskConical,
  Search,
  CalendarDays,
  Download,
  Menu,
  X,
  ChevronLeft,
  ChevronRight,
  CircleHelp,
  SlidersHorizontal,
  ArrowDownWideNarrow,
} from "lucide-react";
import { api, load, percent, season, type Data, type Player } from "./data";
import { Profile, Report, Face, Simulation } from "./Profile";
import "@fontsource-variable/inter/index.css";
import "@fontsource-variable/manrope/index.css";
import "./style.css";

const titles = [
  "Radar de talents",
  "Pépites",
  "Favoris",
  "Comparateur",
  "Joueurs similaires",
  "Compatibilité club",
  "Simulation",
];
const icons = [
  Radar,
  Gem,
  Bookmark,
  GitCompareArrows,
  Users,
  Shield,
  FlaskConical,
];
const norm = (s: string) =>
  s.toLowerCase().normalize("NFD").replace(/\p{M}/gu, "");
const unique = (values: string[]) => [...new Set(values)].sort();
function Comparison({ rows, p }: { rows: Player[]; p: Player }) {
  const [ids, set] = useState([
    p.player_id,
    rows.find((x) => x !== p)!.player_id,
  ]);
  const players = ids.map((id) => rows.find((x) => x.player_id === id)!);
  return (
    <section className="card p-5 max-w-3xl">
      <div className="grid grid-cols-2 gap-3">
        {players.map((x, i) => (
          <div key={i} className="text-center">
            <Face p={x} />
            <select
              aria-label={"Joueur " + (i + 1)}
              className="my-3 w-full"
              value={x.player_id}
              onChange={(e) =>
                set(ids.map((id, j) => (j === i ? +e.target.value : id)))
              }
            >
              {rows.map((y) => (
                <option
                  disabled={y === players[1 - i]}
                  key={y.player_id}
                  value={y.player_id}
                >
                  {y.name}
                </option>
              ))}
            </select>
            {x.latest_club ?? x.club}
          </div>
        ))}
      </div>
      {Object.entries({
        position: "Poste",
        age: "Âge en fin de saison",
        club: "Club de la saison",
        probability: "Score AI",
        minutes: "Minutes",
        apps: "Matchs",
        goals: "Buts",
        assists: "Passes D.",
        long_games: "Matchs ≥ 60′",
        value: "Valeur (M€)",
      }).map(([k, label]) => (
        <div
          className="flex justify-between border-b border-slate-100 py-4"
          key={k}
        >
          {players.map((x, i) => (
            <b className="text-center w-1/3" key={i} style={{ order: i * 2 }}>
              {k === "probability"
                ? percent(x.probability)
                : (x[k as keyof Player] ?? "—")}
            </b>
          ))}
          <small className="order-1 text-center">{label}</small>
        </div>
      ))}
    </section>
  );
}
function App({ data, session }: { data: Data; session?: Session }) {
  const { rows, references, clubs } = data;
  const [tab, change] = useState(0),
    [menu, show] = useState(false),
    [modal, dialog] = useState(""),
    [page, go] = useState(0);
  const [query, q] = useState(""),
    [pos, position] = useState(""),
    [league, l] = useState(""),
    [age, a] = useState(""),
    [sort, order] = useState("Classement");
  const [selected, pick] = useState(rows[0]),
    [fav, save] = useState<number[]>(
      () =>
        session?.favorites ??
        JSON.parse(localStorage.getItem("scout-fav") || "[]"),
    );
  const [club, c] = useState(clubs[0]),
    [ref, r] = useState(references[0].player_id);
  const [matches, set] = useState<Map<number, number>>(),
    [error, fail] = useState("");
  const special = tab === 4 || tab === 5;
  useEffect(() => {
    if (!special) return;
    let live = true;
    set(undefined);
    fail("");
    api<{ player_id: number; fit: number; similarity: number }[]>(
      "matches?" +
        (tab === 4 ? "reference=" + ref : "club=" + encodeURIComponent(club)),
    )
      .then((list) => {
        if (live)
          set(new Map(list.map((x) => [x.player_id, x.fit ?? x.similarity])));
      })
      .catch((e) => {
        if (live) fail(e.message);
      });
    return () => {
      live = false;
    };
  }, [tab, club, ref]);
  function reset() {
    go(0);
    q("");
    position("");
    l("");
    a("");
    order("Classement");
  }
  function navigate(i: number) {
    change(i);
    show(false);
    reset();
    window.scrollTo(0, 0);
  }
  const [saving, pend] = useState(false);
  async function toggle(p: Player) {
    if (saving) return;
    const id = p.player_id,
      next = fav.includes(id) ? fav.filter((v) => v !== id) : [...fav, id];
    if (tab === 2 && modal) dialog("");
    if (session) {
      pend(true);
      try {
        await auth("favorite", { player: id, saved: next.includes(id) });
      } catch {
        alert("Échec de l’enregistrement. Réessayez.");
        return;
      } finally {
        pend(false);
      }
    } else localStorage.setItem("scout-fav", JSON.stringify(next));
    save(next);
  }
  const metric = (p: Player) =>
    special
      ? (matches?.get(p.player_id) ?? 0)
      : tab === 1
        ? (p.gap ?? 0)
        : p.probability * 100;
  const list = rows
    .filter(
      (p) =>
        (tab !== 1 || metric(p) > 0) &&
        (tab !== 2 || fav.includes(p.player_id)) &&
        (!special || matches?.has(p.player_id)) &&
        (!age || p.age === +age) &&
        (!league ||
          league ===
            (p.latest_club ? (p.latest_league ?? "Autre") : p.league)) &&
        (!pos || pos === p.position) &&
        norm([p.name, p.club, p.latest_club].join(" ")).includes(
          norm(query.trim()),
        ),
    )
    .sort((x, y) =>
      sort === "Minutes"
        ? y.minutes - x.minutes
        : sort === "Âge"
          ? x.age - y.age
          : metric(y) - metric(x),
    );
  const last = Math.max(0, Math.ceil(list.length / 10) - 1),
    current = Math.min(page, last),
    visible = list.slice(current * 10, current * 10 + 10);
  const active = visible.includes(selected) ? selected : visible[0];
  function csv() {
    const values = [
      [
        "Nom",
        "Dernier club connu",
        "Date club",
        "Club de la saison",
        "Âge actuel",
        "Poste",
        "Âge fin de saison",
        "Minutes",
        "Score AI (%)",
        titles[tab],
      ],
      ...list.map((p) => [
        p.name,
        p.latest_club ?? "",
        p.club_date ?? "",
        p.club,
        p.age_today ?? "",
        p.position,
        p.age,
        p.minutes,
        (100 * p.probability).toFixed(2),
        metric(p).toFixed(2),
      ]),
    ];
    const link = document.createElement("a");
    link.href = URL.createObjectURL(
      new Blob(
        [
          "\uFEFF" +
            values
              .map((line) =>
                line
                  .map(
                    (x) =>
                      '"' +
                      String(x)
                        .replace(/^([=+@-])/, "'$1")
                        .replaceAll('"', '""') +
                      '"',
                  )
                  .join(";"),
              )
              .join("\n"),
        ],
        { type: "text/csv" },
      ),
    );
    link.download = "AI-Scout.csv";
    link.click();
    setTimeout(() => URL.revokeObjectURL(link.href), 1000);
  }
  const table = tab !== 3 && tab !== 6;
  return (
    <>
      {menu && (
        <button
          className="fixed inset-0 bg-black/30 z-20"
          aria-label="Fermer"
          onClick={() => show(false)}
        />
      )}
      <aside className={menu ? "opened" : ""}>
        <div className="brand">
          <Radar />
          AI Scout
        </div>
        <nav>
          {titles.map((title, i) => {
            const Icon = icons[i];
            return (
              <div key={title}>
                {[0, 3, 6].includes(i) && (
                  <h4>
                    {i === 0
                      ? "Découverte"
                      : i === 3
                        ? "Analyse"
                        : "Laboratoire"}
                  </h4>
                )}
                <button
                  onClick={() => navigate(i)}
                  className={tab === i ? "chosen" : ""}
                >
                  <Icon />
                  {title}
                  {i === 2 && <small>{fav.length}</small>}
                </button>
              </div>
            );
          })}
        </nav>
        <div className="mt-auto">
          <div className="flex items-center gap-2 text-xs mb-5 px-2">
            <i /> FastAPI connecté
          </div>
          <div className="flex gap-3 items-center border-t border-slate-200 pt-5">
            <b className="rounded-full bg-slate-100 p-3">
              {session?.username?.slice(0, 2).toUpperCase() ?? "AK"}
            </b>
            <div className="min-w-0">
              <strong className="block truncate">
                {session?.username ?? "Adam Kaisoum"}
              </strong>
              {session ? (
                <button
                  className="text-xs text-emerald-700"
                  onClick={async () => {
                    try {
                      await auth("logout", {});
                      location.replace("/");
                    } catch {
                      alert("Déconnexion impossible. Réessayez.");
                    }
                  }}
                >
                  Se déconnecter
                </button>
              ) : (
                <small className="block">Recruteur</small>
              )}
            </div>
          </div>
        </div>
      </aside>
      <main>
        <header>
          <button className="hamb" aria-label="Menu" onClick={() => show(true)}>
            <Menu />
          </button>
          <label className="search">
            <Search />
            <input
              value={query}
              placeholder="Rechercher un joueur, un club…"
              onChange={(e) => {
                if (!table) navigate(0);
                q(e.target.value);
                go(0);
              }}
              type="search"
            />
          </label>
          <span className="ml-auto hidden sm:flex gap-2 items-center">
            <CalendarDays /> Saison {season(data.season)}
          </span>
          <button aria-label="Aide" onClick={() => dialog("help")}>
            <CircleHelp />
          </button>
        </header>
        <article>
          <div className="flex items-center gap-3 mb-6">
            <h1>{titles[tab]}</h1>
            {table && (
              <>
                <span className="count">{list.length} joueurs</span>
                <button
                  className="primary ml-auto"
                  disabled={!list.length}
                  onClick={csv}
                  aria-label="Exporter CSV"
                >
                  <Download />
                  <span className="hidden sm:inline">Exporter CSV</span>
                </button>
              </>
            )}
          </div>
          <details className="mb-4 text-sm text-slate-600">
            <summary className="cursor-pointer">
              <span
                className={
                  data.updates.stale ? "text-amber-800" : "text-emerald-700"
                }
              >
                {data.updates.source_date
                  ? "Derniers clubs connus · Base du " +
                    data.updates.source_date.split("-").reverse().join("/") +
                    (data.updates.stale ? " · Source ancienne" : "")
                  : "Clubs historiques · Actualisation en attente"}
              </span>
            </summary>
            <p className="mt-2">
              Dernière vérification{" "}
              {data.updates.checked_at
                ? new Date(data.updates.checked_at).toLocaleString("fr")
                : "en attente"}
              . Transferts recensés jusqu’au {data.updates.transfer_date ?? "—"}
              . Les confirmations officielles plus récentes figurent dans les
              fiches. La recherche accepte aussi le club historique. L’âge du
              tableau, les statistiques, les pépites et les analyses tactiques
              concernent la saison {season(data.season)}.
            </p>
          </details>
          {tab === 3 ? (
            <Comparison rows={rows} p={selected} />
          ) : tab === 6 ? (
            <Simulation p={selected} />
          ) : (
            <>
              {tab === 1 && (
                <p className="mb-4">
                  Écart positif entre les percentiles de score AI et de valeur
                  marchande au même poste, en points.
                </p>
              )}
              {special && (
                <div className="mb-4">
                  <select
                    className="max-w-full"
                    aria-label="Référence"
                    value={tab === 4 ? ref : club}
                    onChange={(e) => {
                      go(0);
                      tab === 4 ? r(+e.target.value) : c(e.target.value);
                    }}
                  >
                    {tab === 4
                      ? references.map((x) => (
                          <option key={x.player_id} value={x.player_id}>
                            {x.name} · {x.latest_club ?? x.club} · {x.position}
                          </option>
                        ))
                      : clubs.map((x) => <option key={x}>{x}</option>)}
                  </select>
                  <p className="mt-2">
                    {tab === 4
                      ? "Proximité statistique au même poste avec un joueur de 23 ans ou plus ayant joué au moins 1 800 minutes."
                      : "Proximité avec les joueurs du club par poste et expérience de sa formation tactique."}
                  </p>
                </div>
              )}
              <div className="layout">
                <div className="min-w-0">
                  <div className="filters">
                    <SlidersHorizontal />
                    {(
                      [
                        [
                          "Postes",
                          pos,
                          position,
                          unique(rows.map((p) => p.position)),
                        ],
                        ["Âges", age, a, ["18", "19", "20", "21"]],
                        [
                          "Ligues",
                          league,
                          l,
                          unique(
                            rows.map((p) =>
                              p.latest_club
                                ? (p.latest_league ?? "Autre")
                                : p.league,
                            ),
                          ),
                        ],
                        ["Tri", sort, order, ["Classement", "Minutes", "Âge"]],
                      ] as const
                    ).map(([label, val, fn, opts]) => (
                      <select
                        key={label}
                        aria-label={label}
                        value={val}
                        onChange={(e) => {
                          fn(e.target.value);
                          go(0);
                        }}
                      >
                        {label !== "Tri" && <option value="">{label}</option>}
                        {opts.map((v) => (
                          <option key={v}>{v}</option>
                        ))}
                      </select>
                    ))}
                    <button title="Réinitialiser" onClick={reset}>
                      <X />
                    </button>
                  </div>
                  <section className="card overflow-hidden">
                    <div className="line headings">
                      <span>#</span>
                      <span>Joueur</span>
                      <span>Poste</span>
                      <span>Âge</span>
                      <span>{tab === 1 ? "Valeur" : "Minutes"}</span>
                      <span className="flex items-center gap-1">
                        {special ? "Indice" : tab === 1 ? "Écart" : "Score AI"}
                        <ArrowDownWideNarrow size={14} />
                      </span>
                    </div>
                    {visible.map((p, i) => (
                      <div
                        className={"line row " + (p === active ? "active" : "")}
                        key={p.player_id}
                        onClick={() => {
                          pick(p);
                          if (matchMedia("(max-width:1000px)").matches)
                            dialog("profile");
                        }}
                      >
                        <small>{current * 10 + i + 1}</small>
                        <button className="text-left flex items-center gap-3 min-w-0">
                          <Face p={p} />
                          <span className="truncate pr-2">
                            <strong>{p.name}</strong>
                            <small className="block truncate">
                              {p.latest_club ?? p.club}
                            </small>
                          </span>
                        </button>
                        <span>
                          <em data-role={p.position}>{p.position}</em>
                        </span>
                        <span>{p.age} ans</span>
                        <span>
                          {tab === 1
                            ? p.value + " M€"
                            : p.minutes.toLocaleString("fr")}
                        </span>
                        <div>
                          <b className="text-emerald-700">
                            {special || tab === 1
                              ? metric(p).toFixed(1)
                              : percent(p.probability)}
                          </b>
                          <div className="track">
                            <div style={{ width: metric(p) + "%" }} />
                          </div>
                        </div>
                        <button
                          aria-label={"Favori " + p.name}
                          aria-pressed={fav.includes(p.player_id)}
                          onClick={(e) => {
                            e.stopPropagation();
                            toggle(p);
                          }}
                        >
                          <Bookmark
                            fill={
                              fav.includes(p.player_id)
                                ? "currentColor"
                                : "none"
                            }
                          />
                        </button>
                      </div>
                    ))}
                    {!visible.length && (
                      <div className="p-8 text-center">
                        {special && !matches
                          ? error || "Recherche…"
                          : tab === 2 && !fav.length
                            ? "Utilisez le marque-page pour enregistrer un joueur."
                            : "Aucun joueur trouvé."}
                      </div>
                    )}
                    <footer>
                      <small>
                        Page {current + 1} sur {last + 1}
                      </small>
                      <button
                        aria-label="Précédente"
                        disabled={!current}
                        onClick={() => go(current - 1)}
                      >
                        <ChevronLeft />
                      </button>
                      <button
                        aria-label="Suivante"
                        disabled={current === last}
                        onClick={() => go(current + 1)}
                      >
                        <ChevronRight />
                      </button>
                    </footer>
                  </section>
                </div>
                {active && (
                  <div className="side">
                    <Profile
                      p={active}
                      rows={rows}
                      saved={fav.includes(active.player_id)}
                      toggle={() => toggle(active)}
                      open={() => dialog("report")}
                      compare={() => {
                        pick(active);
                        navigate(3);
                      }}
                    />
                  </div>
                )}
              </div>
            </>
          )}
        </article>
      </main>
      {modal && (
        <dialog
          ref={(el) => {
            if (el && !el.open) el.showModal();
          }}
          onClose={() => dialog("")}
        >
          <button
            className="float-right mb-3 print:hidden"
            aria-label="Fermer"
            onClick={() => dialog("")}
          >
            <X />
          </button>
          {modal === "help" ? (
            <>
              <h2>Comprendre le score AI</h2>
              <p className="mt-4">
                Le modèle Application estime la probabilité de jouer au moins 1
                500 minutes en {season(data.target)} dans les huit championnats
                étudiés. Il utilise les statistiques de {season(data.season)}.
                Un score élevé ne garantit pas une carrière réussie.
              </p>
              <p className="mt-3">
                Le radar situe le joueur parmi ses pairs du même poste. Les
                indices de similarité et de compatibilité vont de 0 à 100 et ne
                sont pas des probabilités.{" "}
                {session
                  ? "Les favoris sont privés et liés à votre compte."
                  : "Les favoris restent dans ce navigateur."}
              </p>
            </>
          ) : modal === "report" ? (
            <Report p={active} />
          ) : (
            <div className="clear-both">
              <Profile
                p={active}
                rows={rows}
                saved={fav.includes(active.player_id)}
                toggle={() => toggle(active)}
                open={() => dialog("report")}
                compare={() => {
                  dialog("");
                  navigate(3);
                }}
              />
            </div>
          )}
        </dialog>
      )}
    </>
  );
}
const root = createRoot(document.getElementById("root")!);
root.render(<div className="p-10">Chargement des joueurs…</div>);
async function start() {
  const session: Session | undefined = import.meta.env.DEV
    ? undefined
    : await auth("me");
  if (session && !session.username) {
    root.render(<Login />);
    return;
  }
  root.render(<App data={await load()} session={session} />);
}
start().catch((e) =>
  root.render(
    <div className="p-10">
      {e.message}
      <button className="primary mt-4" onClick={() => location.reload()}>
        Réessayer
      </button>
    </div>,
  ),
);
