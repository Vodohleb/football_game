import { UserRound } from 'lucide-react';

import { PlayerPortrait } from '@/components/players/PlayerPortrait';
import { cn } from '@/utils/cn';

interface QuizPlayerPhotoProps {
  name: string;
  photoUrl?: string | null;
  revealed?: boolean;
  className?: string;
  priority?: boolean;
}

/**
 * Shared quiz portrait. Uses the real photo when available and the neutral
 * Football Arena bust otherwise. The footballer's name is never rendered (or
 * used in alt text / fallback initials) until the round is revealed.
 */
export function QuizPlayerPhoto({
  name,
  photoUrl,
  revealed = false,
  className,
  priority = false,
}: QuizPlayerPhotoProps) {
  return (
    <div
      className={cn(
        'relative aspect-[4/5] w-full overflow-hidden rounded-3xl border border-white/10 bg-gradient-to-b from-bg-secondary to-[#070b12]',
        className,
      )}
    >
      <PlayerPortrait
        name={revealed ? name : '?'}
        photoUrl={photoUrl}
        priority={priority}
        loading={priority ? 'eager' : 'lazy'}
        className="h-full w-full"
        imageClassName="object-cover object-top"
      />
      <div className="pointer-events-none absolute inset-0 bg-gradient-to-t from-black/70 via-transparent to-transparent" />
      {!revealed && (
        <div className="absolute left-3 top-3 flex items-center gap-1.5 rounded-full border border-white/15 bg-black/45 px-2.5 py-1 text-[9px] font-bold uppercase tracking-[0.16em] text-text-secondary backdrop-blur-sm">
          <UserRound className="h-3 w-3" />
          Футболист
        </div>
      )}
    </div>
  );
}
