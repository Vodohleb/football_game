import { PlayerCard, type PlayerCardProps } from '@/components/cards/PlayerCard';

export type PlayerCardMediumProps = Omit<PlayerCardProps, 'size'>;

export function PlayerCardMedium(props: PlayerCardMediumProps) {
  return <PlayerCard {...props} size="md" />;
}
