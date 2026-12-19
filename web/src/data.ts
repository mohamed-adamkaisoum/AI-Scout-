export type Player = {
  latest_club?: string;
  latest_league?: string;
  club_date?: string;
  age_today?: number;
  photo?: string;
  market?: number;
  confirmation?: string;
  moves?: [string, string, string][];
  player_id: number;
  name: string;
  position: string;
  league: string;
  club: string;
  age: number;
  minutes: number;
  rank: number;
  probability: number;
  image_url: string;
  apps: number;
  goals: number;
  assists: number;
  average: number;
  recent: number;
  long_games: number;
  value: number | null;
  gap: number | null;
  score: number;
};
export type Reference = Pick<
  Player,
  "name" | "club" | "position" | "player_id" | "latest_club"
>;
type Listing = {
  season: number;
  target_season: number;
  total: number;
  players: Player[];
};
export async function api<T>(url: string, body?: object): Promise<T> {
  const r = await fetch(
    "/v1/" + url,
    body
      ? {
          method: "POST",
          headers: { "Content-Type": "application/json", "X-Scout": "1" },
          body: JSON.stringify(body),
        }
      : {},
  );
  if (r.status === 401) location.reload();
  if (!r.ok)
    throw Error(
      r.status === 422
        ? "Vérifiez les minutes et le nombre de matchs."
        : "Données indisponibles. Vérifiez le serveur FastAPI.",
    );
  return r.json();
}
export async function load() {
  const [catalog, page] = await Promise.all([
    api<{
      season: number;
      clubs: string[];
      references: Reference[];
      updates: {
        source_date: string | null;
        checked_at: string | null;
        transfer_date: string | null;
        stale: boolean;
      };
      profiles: Player[];
    }>("scouting"),
    api<Listing>("players?limit=100"),
  ]);
  const players = page.players;
  while (players.length < page.total) {
    const next = await api<Listing>(
      "players?limit=100&offset=" + players.length,
    );
    if (!next.players.length) throw Error("Classement incomplet");
    players.push(...next.players);
  }
  const profiles = new Map(catalog.profiles.map((p) => [p.player_id, p]));
  const rows = players.map((p) => {
    const extra = profiles.get(p.player_id);
    if (
      !extra ||
      catalog.season !== page.season ||
      Math.abs(extra.score - p.probability) > 0.00001
    )
      throw Error("Synchronisez profiles.csv avec le modèle publié.");
    return { ...extra, ...p, image_url: extra.photo || extra.image_url };
  });
  return { ...catalog, rows, season: page.season, target: page.target_season };
}
export type Data = Awaited<ReturnType<typeof load>>;
export const percent = (v: number) =>
  (100 * v).toFixed(1).replace(".", ",") + " %";
export const season = (year: number) => year + "/" + String(year + 1).slice(-2);
