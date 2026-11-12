export interface ApiErrorPayload {
  code: string;
  message: string;
  details?: unknown;
}

export interface ApiMeta {
  page: number;
  limit: number;
  total: number;
  total_pages: number;
}

export interface ApiEnvelope<T> {
  success: boolean;
  data: T;
  meta: ApiMeta | null;
}

export type Rarity =
  | 'common'
  | 'rare'
  | 'special'
  | 'world_class'
  | 'icon'
  | 'legend';

export interface User {
  id: string;
  email: string;
  username: string;
  role: 'user' | 'admin' | 'superadmin';
  status: 'active' | 'blocked' | 'deleted';
  email_verified: boolean;
  created_at: string;
}

export interface Profile {
  display_name: string | null;
  avatar_url: string | null;
  level: number;
  xp: number;
  total_games: number;
  wins: number;
  losses: number;
}

export interface Wallet {
  balance: number;
}

export interface WalletDetail extends Wallet {
  updated_at: string;
}

export interface MeData {
  user: User;
  profile: Profile | null;
  wallet: Wallet | null;
}

export interface UserSettings {
  language: string;
  theme: 'dark' | 'light' | 'system';
  email_notifications: boolean;
  push_notifications: boolean;
  show_online_status: boolean;
}

export interface GameStatistics {
  game_code: string;
  game_name: string | null;
  games_played: number;
  wins: number;
  losses: number;
  rating: number | null;
  best_score: number;
  total_score: number;
  average_score: number;
  coins_earned: number;
  xp_earned: number;
  last_played_at: string | null;
  pvp_matches: number;
  pvp_wins: number;
  pvp_losses: number;
  pvp_draws: number;
}

export interface UserStatistics {
  username: string;
  overall: {
    total_games: number;
    wins: number;
    losses: number;
    win_rate: number;
    level: number;
    xp: number;
  };
  overall_rating: number | null;
  games: GameStatistics[];
  achievements: { code: string; title: string; unlocked_at: string }[];
}

export interface PublicProfile {
  username: string;
  display_name: string | null;
  avatar_url: string | null;
  level: number;
  total_games: number;
  wins: number;
  losses: number;
  win_rate: number;
  achievements_count: number;
  overall_rating: number | null;
}

export interface Tokens {
  access_token: string;
  token_type: string;
  expires_in: number;
}

export interface AuthData {
  user: User;
  tokens: Tokens;
  verification_token?: string | null;
}

export interface Card {
  id: string;
  player_id: string;
  player_name: string;
  player_full_name: string;
  nationality: string;
  position: string;
  club: string;
  league: string;
  card_name: string;
  rarity: Rarity;
  overall_rating: number;
  pace: number;
  shooting: number;
  passing: number;
  dribbling: number;
  defending: number;
  physical: number;
  card_design: string | null;
  season: string | null;
  is_active: boolean;
  created_at: string;
  photo_url?: string | null;
  special_name?: string | null;
  card_version?: number;
  release_date?: string | null;
  nationality_code?: string | null;
  flag_url?: string | null;
  club_short_name?: string | null;
  league_short_name?: string | null;
  club_logo_url?: string | null;
  league_logo_url?: string | null;
}

export interface CardDetail extends Card {
  player: {
    id: string;
    full_name: string;
    short_name: string;
    nationality: string;
    primary_position: string;
    card_position: string | null;
    current_club: string;
    league: string;
    photo_url: string | null;
  };
}

export interface UserCard {
  id: string;
  card_id: string;
  acquired_from: string;
  acquired_at: string;
  is_active: boolean;
  card: Card;
}

export interface DuplicateGroup {
  card: Card;
  count: number;
  instances: {
    id: string;
    acquired_from: string;
    acquired_at: string;
    is_active: boolean;
  }[];
}

export interface CollectionSummary {
  total_cards: number;
  unique_cards: number;
  duplicate_cards: number;
  best_rating: number | null;
  average_rating: number | null;
  by_rarity: Partial<Record<Rarity, number>>;
  best_card: UserCard | null;
}

export interface PackProbability {
  rarity: Rarity;
  probability: number;
  guaranteed: boolean;
  min_rating: number | null;
  max_rating: number | null;
}

export interface Pack {
  id: string;
  code: string;
  name: string;
  description: string | null;
  price: number;
  cards_count: number;
  image_url: string | null;
  category: string;
  min_rarity: Rarity | null;
  special_names: string[];
  purchase_limit_per_user: number | null;
  purchase_limit_period: 'daily' | 'weekly' | 'lifetime' | null;
  walkout_min_rarity: Rarity | null;
  walkout_min_overall: number | null;
  is_active: boolean;
  available_from: string | null;
  available_to: string | null;
  probabilities: PackProbability[];
}

export interface PackOpening {
  id: string;
  pack_id: string;
  pack_name: string;
  coins_spent: number;
  balance_after: number;
  cards: UserCard[];
  walkout: boolean;
  top_rarity: Rarity | null;
  created_at: string;
}

export interface PackOpenResult {
  opening_id: string;
  pack_id: string;
  pack_code: string;
  pack_name: string;
  pack_category: string;
  min_rarity: Rarity | null;
  coins_spent: number;
  balance: number;
  cards: UserCard[];
  walkout: boolean;
  walkout_card_id: string | null;
  walkout_reason: 'rarity' | 'overall' | null;
  top_rarity: Rarity | null;
}

export interface FormationSlot {
  slot_id: string;
  position: string;
}

export interface Formation {
  code: string;
  name: string;
  slots: FormationSlot[];
}

export interface SquadPlayer {
  id: string;
  slot_id: string;
  position: string;
  user_card_id: string;
  card: Card;
}

export interface Squad {
  id: string;
  name: string;
  formation: string;
  is_active: boolean;
  players: SquadPlayer[];
  rating: number;
  filled_slots: number;
  total_slots: number;
  created_at: string;
  updated_at: string;
}

export interface SquadSummary {
  id: string;
  name: string;
  formation: string;
  is_active: boolean;
  players_count: number;
  created_at: string;
  updated_at: string;
}

export interface GameType {
  id: string;
  code: string;
  name: string;
  description: string | null;
  is_active: boolean;
}

export interface GameSession {
  session_id: string;
  game: GameType;
  mode: string | null;
  status: string;
  started_at: string;
  expires_at: string;
  time_limit_seconds: number;
  server_time: string;
  state: Record<string, unknown> | null;
}

export interface GameResult {
  session_id: string;
  game_code: string;
  game_name: string;
  status: string;
  score: number;
  coins_earned: number;
  xp_earned: number;
  duration_seconds: number;
  completed_at: string;
  result_data: Record<string, unknown>;
  replayed: boolean;
}

export interface GameActionResponse {
  session_id: string;
  game_code: string;
  status: string;
  finished: boolean;
  message: string | null;
  state: Record<string, unknown> | null;
  result: GameResult | null;
}

export interface CardIdentity {
  special_name?: string | null;
  card_version?: number;
  release_date?: string | null;
  nationality_code?: string | null;
  flag_url?: string | null;
  club_short_name?: string | null;
  league_short_name?: string | null;
  club_logo_url?: string | null;
  league_logo_url?: string | null;
}

export interface CardSnapshot extends CardIdentity {
  card_id: string;
  card_name: string;
  player_id: string;
  player_name: string;
  player_full_name: string;
  nationality: string;
  position: string;
  club: string;
  league: string;
  rarity: Rarity;
  overall_rating: number;
  photo_url?: string | null;
  stats: {
    pace: number;
    shooting: number;
    passing: number;
    dribbling: number;
    defending: number;
    physical: number;
    overall_rating: number;
  };
}

export interface CardStatComparison {
  stat: string;
  label: string;
  card_a: number;
  card_b: number;
  delta: number;
}

export interface CardComparison {
  card_a: Card;
  card_b: Card;
  overall_delta: number;
  stat_deltas: CardStatComparison[];
}

export interface DraftPick extends CardSnapshot {
  slot_id: string;
  slot_position: string;
  position_match: boolean;
}

export interface DraftCaptainOption extends CardSnapshot {
  captain_bonus: string;
  captain_bonus_label: string;
  captain_bonus_description: string;
}

export interface DraftChemistryLink {
  from_index: number;
  to_index: number;
  from_slot: string;
  to_slot: string;
  strength: number;
  color: 'red' | 'yellow' | 'green';
}

export interface DraftLineRatings {
  attack: number;
  midfield: number;
  defense: number;
  goalkeeper: number;
}

export interface DraftCondition {
  code: string;
  title: string;
  passed: boolean;
  value: number;
  target: number;
  description: string;
}

export interface DraftState {
  mode: string;
  formation: string;
  difficulty: string;
  difficulty_label: string;
  challenge: string | null;
  challenge_title: string | null;
  challenge_description: string | null;
  round: number;
  total_rounds: number;
  positions: string[];
  slot_ids: string[];
  picks: DraftPick[];
  options: CardSnapshot[];
  captain_options: DraftCaptainOption[];
  captain: DraftCaptainOption | null;
  captain_confirmed: boolean;
  chemistry: number;
  chemistry_links: DraftChemistryLink[];
  line_ratings: DraftLineRatings;
  average_ovr: number;
  overall_rating: number;
  score: number;
  position_matches: number;
  conditions: DraftCondition[];
  conditions_passed: boolean;
  finished: boolean;
}

export interface DraftChallenge {
  code: string;
  title: string;
  description: string;
  rule: string;
  target: unknown;
}

export interface DraftDifficulty {
  code: string;
  label: string;
  description: string;
  reward_multiplier: number;
}

export interface DraftConfig {
  modes: string[];
  difficulties: DraftDifficulty[];
  captain_bonuses: { code: string; label: string; description: string }[];
  challenges: DraftChallenge[];
}

export interface DraftHistoryItem {
  session_id: string;
  mode: string | null;
  score: number;
  coins_earned: number;
  xp_earned: number;
  completed_at: string;
  result_data: {
    formation?: string;
    chemistry?: number;
    overall_rating?: number;
    average_ovr?: number;
    challenge?: string | null;
    challenge_title?: string | null;
    conditions_passed?: boolean;
    captain?: CardSnapshot | null;
    picks?: DraftPick[];
    reward_multiplier?: { coins: number; xp: number; completed_today: number };
    [key: string]: unknown;
  };
}

export interface MatchHistoryItem {
  id: string;
  source: 'solo' | 'pvp';
  game_code: string;
  game_name: string;
  score: number;
  coins_earned: number;
  xp_earned: number;
  duration_seconds: number | null;
  result: string | null;
  rating_delta: number | null;
  opponent_username: string | null;
  played_at: string;
  mode: string | null;
}

export interface CareerEntry {
  team: string;
  league?: string | null;
  country?: string | null;
  position?: string | null;
  start_year?: number | null;
  end_year?: number | null;
  years: string;
  loan: boolean;
  current: boolean;
}

export interface MiniGamePlayerProfile {
  name: string;
  short_name?: string | null;
  club: string;
  club_short_name?: string | null;
  league?: string | null;
  league_short_name?: string | null;
  nationality: string;
  nationality_code?: string | null;
  position: string;
  photo_url?: string | null;
  photo_source?: string | null;
  is_retired?: boolean;
  career_start_year?: number | null;
  career_end_year?: number | null;
  achievements?: string[];
}

export interface GuessRoundResult {
  correct: boolean;
  points: number;
  answer: string;
  profile: MiniGamePlayerProfile;
  time_bonus?: number;
}

export interface GuessPlayerState {
  mode: string;
  difficulty: string;
  difficulty_label: string;
  player_difficulty: string;
  player_difficulty_label: string;
  round: number;
  attempts: number;
  max_attempts: number;
  base_score: number;
  potential_score: number;
  career: CareerEntry[];
  nationality: string;
  nationality_code?: string | null;
  position: string;
  photo_url?: string | null;
  is_retired?: boolean;
  career_start_year?: number | null;
  career_end_year?: number | null;
  score: number;
  round_score: number;
  streak: number;
  best_streak: number;
  correct_count: number;
  wrong_count: number;
  used_count: number;
  awaiting_next: boolean;
  round_result: GuessRoundResult | null;
  finished: boolean;
  answer?: string;
  player?: MiniGamePlayerProfile;
  player_id?: string;
}

export interface MysteryHint {
  key: 'nationality' | 'league' | 'position' | 'club';
  label: string;
  revealed: boolean;
  value?: string;
  nationality_code?: string | null;
  short_name?: string | null;
}

export interface MysteryRoundResult {
  correct: boolean;
  points: number;
  answer: string;
  profile: MiniGamePlayerProfile;
  hints_revealed: number;
}

export interface MysteryPlayerState {
  mode: string;
  round: number;
  photo_url?: string | null;
  is_retired?: boolean;
  hint_rewards?: number[];
  hints: MysteryHint[];
  hints_total: number;
  hints_revealed: number;
  hints_remaining: number;
  potential_score: number;
  attempts: number;
  max_attempts: number;
  can_answer: boolean;
  score: number;
  round_score: number;
  streak: number;
  best_streak: number;
  correct_count: number;
  wrong_count: number;
  used_count: number;
  awaiting_next: boolean;
  round_result: MysteryRoundResult | null;
  finished: boolean;
  answer?: string;
  player?: MiniGamePlayerProfile;
  player_id?: string;
}

export interface PenaltyShot {
  shot: number;
  sector: number;
  keeper_sector: number;
  keeper_zone?: number;
  keeper_guess?: number | null;
  keeper_guess_correct?: boolean;
  goal: boolean;
  streak?: number;
  keeper_read?: boolean;
}

export interface PenaltyState {
  mode: string;
  difficulty: string;
  difficulty_label: string;
  keeper_speed: number;
  shots: number;
  max_shots: number;
  goals: number;
  saves: number;
  accuracy: number;
  streak: number;
  best_streak: number;
  keeper_guesses: number;
  keeper_guesses_correct: number;
  keeper_guess_accuracy: number;
  score: number;
  log: PenaltyShot[];
  finished: boolean;
}

export interface HigherLowerState {
  mode: string;
  round: number;
  total_rounds: number;
  score: number;
  mistakes: number;
  max_mistakes: number;
  streak: number;
  best_streak: number;
  correct_answers: number;
  multiplier: number;
  stat: string;
  current: CardSnapshot;
  next: CardSnapshot;
  log: {
    round: number;
    stat: string;
    current_player: string;
    current_value: number;
    next_player: string;
    next_value: number;
    choice: string;
    correct: boolean;
    points?: number;
    multiplier?: number;
    streak?: number;
  }[];
  finished: boolean;
}

export interface TikiCell {
  cell_id: number;
  position: string;
  nationality: string;
}

export interface TikiState {
  mode: string;
  cells: TikiCell[];
  filled: Record<
    string,
    { player_id: string; player_name: string; player_full_name: string }
  >;
  score: number;
  mistakes: number;
  max_mistakes: number;
  completed_lines: number;
  lines: number[][];
  finished: boolean;
}

export interface Player {
  id: string;
  full_name: string;
  short_name: string;
  first_name?: string | null;
  last_name?: string | null;
  alternative_names?: string[];
  nationality: string;
  birth_date: string | null;
  primary_position: string;
  secondary_positions: string[];
  current_club: string;
  league: string;
  photo_url: string | null;
  photo_source?: string | null;
  career_start_year?: number | null;
  career_end_year?: number | null;
  is_retired?: boolean;
  popularity_level?: number;
  achievements?: string[];
  quiz_enabled?: boolean;
  is_active: boolean;
}

export interface PlayerDetail extends Player {
  height_cm?: number | null;
  preferred_foot?: string | null;
  gender?: string;
  data_provider?: string | null;
  data_status?: string;
  attribute_version?: number;
  career: {
    team_name: string;
    team_type: string;
    league: string | null;
    start_date: string | null;
    end_date: string | null;
    appearances: number | null;
    goals: number | null;
    trophies: string[];
    source: string;
    verified_at: string | null;
  }[];
  facts: {
    fact_type: string;
    text: string;
    source: string;
    source_url: string | null;
    verified_at: string | null;
  }[];
  attributes?: {
    attribute_version: number;
    overall_rating: number;
    pace: number;
    shooting: number;
    passing: number;
    dribbling: number;
    defending: number;
    physical: number;
    calculation_source: string;
    created_at: string;
  }[];
}

export interface Quest {
  user_quest_id: string;
  code: string;
  title: string;
  description: string | null;
  event_type: string;
  period: string;
  target_value: number;
  reward_coins: number;
  reward_xp: number;
  progress: number;
  status: string;
  period_key: string;
  assigned_at: string;
  completed_at: string | null;
  claimed_at: string | null;
}

export interface ClaimResult {
  user_quest_id: string;
  status: string;
  coins_earned: number;
  xp_earned: number;
}

export interface Achievement {
  code: string;
  title: string;
  description: string | null;
  icon_url: string | null;
  condition_type: string;
  condition_value: number;
  reward_coins: number;
  reward_xp: number;
}

export interface UserAchievement {
  code: string;
  title: string;
  description: string | null;
  icon_url: string | null;
  unlocked_at: string;
  reward_coins: number;
  reward_xp: number;
}

export interface AchievementProgress {
  code: string;
  current_value: number;
  target_value: number;
  progress_percent: number;
  unlocked: boolean;
  unlocked_at: string | null;
}

export interface LeaderboardEntry {
  rank: number;
  user_id: string;
  username: string;
  display_name: string | null;
  avatar_url: string | null;
  level: number;
  rating: number;
  matches_played: number;
  wins: number;
  losses: number;
  draws: number;
  win_rate: number;
}

export interface DailyLeaderboardEntry {
  rank: number;
  user_id: string;
  username: string;
  display_name: string | null;
  avatar_url: string | null;
  level: number;
  score: number;
  completed_at: string;
}

export interface WeeklyLeaderboardEntry {
  rank: number;
  user_id: string;
  username: string;
  display_name: string | null;
  avatar_url: string | null;
  level: number;
  rating_delta: number;
  matches: number;
}

export interface GameRatingEntry {
  game_code: string;
  game_name: string;
  rating: number;
  rank: number;
  matches_played: number;
  wins: number;
  losses: number;
  draws: number;
}

export interface Season {
  id: string;
  code: string;
  name: string;
  starts_at: string;
  ends_at: string;
  is_active: boolean;
}

export interface MyLeaderboard {
  global_rating: number;
  global_rank: number;
  matches_played: number;
  wins: number;
  losses: number;
  draws: number;
  season: Season | null;
  season_rank: number | null;
  weekly_delta: number;
  weekly_rank: number | null;
  games: GameRatingEntry[];
}

export interface WalletTransaction {
  id: string;
  amount: number;
  balance_after: number;
  type: string;
  reference_id: string | null;
  description: string | null;
  created_at: string;
}

export interface XpProgress {
  level: number;
  xp: number;
  current_level_xp: number;
  next_level_xp: number | null;
  xp_to_next_level: number;
  progress_percent: number;
  max_level: number;
}

export interface PvpMember {
  user_id: string;
  username: string;
  status: string;
  ready: boolean;
  avatar_url: string | null;
  rating: number | null;
}

export interface PvpPlayer {
  user_id: string;
  username: string;
}

export interface PvpMatchState {
  match_id: string;
  game_code: string;
  status: string;
  round: number;
  total_rounds: number;
  players: PvpPlayer[];
  scores: Record<string, number>;
  submitted: string[];
  log: {
    round: number;
    results: {
      username: string;
      sector?: number;
      keeper_sector?: number;
      goal?: boolean;
      option?: number;
      correct_option?: number;
      correct?: boolean;
    }[];
  }[];
  finished: boolean;
  winner: string | null;
  round_deadline: string | null;
  round_seconds: number;
  server_time: string;
  question?: { text: string; options: string[] };
}

export interface PvpMatchResult extends PvpMatchState {
  players_detail: {
    user_id: string;
    username: string;
    score: number;
    result: string | null;
    rating_before: number | null;
    rating_after: number | null;
    rating_delta: number | null;
  }[];
}

export interface PvpRoom {
  id: string;
  code: string;
  game_code: string;
  status: 'WAITING' | 'IN_PROGRESS' | 'FINISHED' | 'CANCELLED' | 'EXPIRED';
  host_username: string | null;
  members: PvpMember[];
  match_id: string | null;
  match_state: PvpMatchState | null;
  created_at: string;
  expires_at: string;
}

export interface PvpQuickMatch {
  matched: boolean;
  room_id: string | null;
  match_id: string | null;
  opponent_username: string | null;
  opponent_user_id: string | null;
  opponent_rating: number | null;
  opponent_avatar_url: string | null;
  queue_position: number | null;
  waiting_seconds: number | null;
  message: string;
}

export interface PvpEvent<T = unknown> {
  type: string;
  data: T;
}

export interface AdminUser {
  id: string;
  email: string;
  username: string;
  role: string;
  status: string;
  email_verified: boolean;
  created_at: string;
  last_login_at: string | null;
}

export interface AdminTransaction {
  id: string;
  user_id: string;
  username: string;
  email: string;
  amount: number;
  balance_after: number;
  type: string;
  description: string | null;
  created_at: string;
}

export interface AuditLog {
  id: string;
  admin_user_id: string | null;
  admin_username: string | null;
  action: string;
  entity_type: string | null;
  entity_id: string | null;
  details: Record<string, unknown>;
  created_at: string;
}

export interface AntiCheatEvent {
  id: string;
  user_id: string | null;
  username: string | null;
  event_type: string;
  severity: string;
  details: Record<string, unknown>;
  resolved: boolean;
  created_at: string;
}

export interface AnalyticsOverview {
  users_total: number;
  users_active: number;
  users_blocked: number;
  new_users_today: number;
  game_sessions_total: number;
  games_completed: number;
  active_sessions: number;
  pvp_matches_finished: number;
  packs_opened_total: number;
  coins_total: number;
  anti_cheat_events_total: number;
  anti_cheat_events_unresolved: number;
}

export interface AdminPack extends Pack {
  probabilities: PackProbability[];
}

export interface AdminQuestion {
  id: string;
  game_code: string;
  question_data: Record<string, unknown>;
  correct_answer: unknown;
  difficulty: string | null;
  is_active: boolean;
  created_at: string;
}

export interface AdminMatchParticipant {
  user_id: string;
  username: string;
  score: number;
  result: string | null;
  rating_delta: number | null;
}

export interface AdminMatch {
  id: string;
  source: 'solo' | 'pvp';
  game_code: string;
  game_name: string;
  status: string;
  started_at: string;
  finished_at: string | null;
  winner_username: string | null;
  participants: AdminMatchParticipant[];
}

export interface GamePopularity {
  game_code: string;
  game_name: string;
  sessions: number;
  completed: number;
  unique_players: number;
  average_score: number;
  pvp_matches: number;
  popularity: number;
}

export interface UploadResult {
  url: string;
  filename: string;
  content_type: string;
  size: number;
}

export interface AppSetting {
  key: string;
  value: unknown;
  description: string | null;
  updated_by: string | null;
  updated_at: string;
}
