import { GuessPlayerGame } from '@/components/games/GuessPlayerGame';
import { MysteryPlayerGame } from '@/components/games/MysteryPlayerGame';

interface HintGameProps {
  gameCode: 'guess_player' | 'mystery_player';
  variant: 'guess' | 'mystery';
}

export function HintGame({ gameCode, variant }: HintGameProps) {
  const isMystery = gameCode === 'mystery_player' || variant === 'mystery';
  return isMystery ? <MysteryPlayerGame /> : <GuessPlayerGame />;
}
