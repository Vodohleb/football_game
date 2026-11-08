import type { Card, CardSnapshot, Rarity } from '@/types/api';

export interface PlayerCardStats {
  pace: number;
  shooting: number;
  passing: number;
  dribbling: number;
  defending: number;
  physical: number;
}

export interface PlayerCardData {
  id: string;
  name: string;
  fullName: string;
  position: string;
  nationality: string;
  nationalityCode?: string | null;
  flagUrl?: string | null;
  club: string;
  clubShortName?: string | null;
  clubLogoUrl?: string | null;
  league: string;
  leagueShortName?: string | null;
  leagueLogoUrl?: string | null;
  rarity: Rarity;
  rating: number;
  stats: PlayerCardStats;
  cardName?: string;
  specialName?: string | null;
  cardVersion?: number;
  releaseDate?: string | null;
  photoUrl?: string | null;
}

export function cardToData(card: Card): PlayerCardData {
  return {
    id: card.id,
    name: card.player_name,
    fullName: card.player_full_name,
    position: card.position,
    nationality: card.nationality,
    nationalityCode: card.nationality_code,
    flagUrl: card.flag_url,
    club: card.club,
    clubShortName: card.club_short_name,
    clubLogoUrl: card.club_logo_url,
    league: card.league,
    leagueShortName: card.league_short_name,
    leagueLogoUrl: card.league_logo_url,
    rarity: card.rarity,
    rating: card.overall_rating,
    cardName: card.card_name,
    specialName: card.special_name,
    cardVersion: card.card_version,
    releaseDate: card.release_date,
    photoUrl: card.photo_url ?? null,
    stats: {
      pace: card.pace,
      shooting: card.shooting,
      passing: card.passing,
      dribbling: card.dribbling,
      defending: card.defending,
      physical: card.physical,
    },
  };
}

export function snapshotToData(snapshot: CardSnapshot): PlayerCardData {
  return {
    id: snapshot.card_id,
    name: snapshot.player_name,
    fullName: snapshot.player_full_name,
    position: snapshot.position,
    nationality: snapshot.nationality,
    nationalityCode: snapshot.nationality_code,
    flagUrl: snapshot.flag_url,
    club: snapshot.club,
    clubShortName: snapshot.club_short_name,
    clubLogoUrl: snapshot.club_logo_url,
    league: snapshot.league,
    leagueShortName: snapshot.league_short_name,
    leagueLogoUrl: snapshot.league_logo_url,
    rarity: snapshot.rarity,
    rating: snapshot.overall_rating,
    cardName: snapshot.card_name,
    specialName: snapshot.special_name,
    cardVersion: snapshot.card_version,
    releaseDate: snapshot.release_date,
    photoUrl: snapshot.photo_url ?? null,
    stats: {
      pace: snapshot.stats.pace,
      shooting: snapshot.stats.shooting,
      passing: snapshot.stats.passing,
      dribbling: snapshot.stats.dribbling,
      defending: snapshot.stats.defending,
      physical: snapshot.stats.physical,
    },
  };
}

export function normalizeCard(card: Card | CardSnapshot): PlayerCardData {
  return 'stats' in card ? snapshotToData(card) : cardToData(card);
}
