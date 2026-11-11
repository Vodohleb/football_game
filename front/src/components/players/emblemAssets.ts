import { CLUB_EMBLEMS, LEAGUE_EMBLEMS } from '@/constants/emblems';

const LEAGUE_ALIASES: Record<string, string> = {
  'La Liga': 'LALIGA EA SPORTS',
  'Ligue 1': "Ligue 1 McDonald's",
  'Serie A': 'Serie A Enilive',
  'Saudi Pro League': 'ROSHN Saudi League',
  'Primeira Liga': 'Liga Portugal',
  'Liga MX': 'Liga BBVA MX',
  'Brasileirão': 'Liga do Brasil',
  'Süper Lig': 'Trendyol Süper Lig',
  'Super Lig': 'Trendyol Süper Lig',
  'Jupiler Pro League': '1A Pro League',
  'Belgian Pro League': '1A Pro League',
  'Women’s Super League': 'Barclays WSL',
  "Women's Super League": 'Barclays WSL',
  'Première Ligue': 'Arkema PL',
  'Frauen-Bundesliga': 'GPFBL',
  'Liga F': 'Liga F Moeve',
};

function pick(record: Record<string, string>, name: string | null | undefined) {
  if (!name) {
    return undefined;
  }
  const trimmed = name.trim();
  return record[trimmed] ?? record[trimmed.replace(/\s+/g, ' ')];
}

export function clubEmblemUrl(name: string | null | undefined) {
  return pick(CLUB_EMBLEMS, name);
}

export function leagueEmblemUrl(name: string | null | undefined) {
  const direct = pick(LEAGUE_EMBLEMS, name);
  if (direct) {
    return direct;
  }
  const alias = name ? LEAGUE_ALIASES[name.trim()] : undefined;
  return alias ? pick(LEAGUE_EMBLEMS, alias) : undefined;
}
