import { PlayerCard, type PlayerCardProps } from '@/components/cards/PlayerCard';

export type PlayerCardMiniProps = Omit<PlayerCardProps, 'size'>;

export function PlayerCardMini(props: PlayerCardMiniProps) {
  return <PlayerCard {...props} size="sm" />;
}
