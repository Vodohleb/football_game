import { PlayerCard, type PlayerCardProps } from '@/components/cards/PlayerCard';

export type PlayerCardLargeProps = Omit<PlayerCardProps, 'size'>;

export function PlayerCardLarge(props: PlayerCardLargeProps) {
  return <PlayerCard {...props} size="lg" />;
}
