import { useLocation } from 'react-router-dom';

export type SectionKey =
  | 'dashboard'
  | 'games'
  | 'competitions'
  | 'club'
  | 'packs'
  | 'ranks'
  | 'profile'
  | 'system';

/** Maps the current route to its own lighting composition (tz_3.0, block 1.4). */
export function resolveSection(pathname: string): SectionKey {
  if (pathname.startsWith('/app/games')) {
    return 'games';
  }
  if (pathname.startsWith('/app/competitions')) {
    return 'competitions';
  }
  if (pathname.startsWith('/app/club')) {
    return 'club';
  }
  if (pathname.startsWith('/app/shop')) {
    return 'packs';
  }
  if (
    pathname.startsWith('/app/leaderboard') ||
    pathname.startsWith('/app/quests') ||
    pathname.startsWith('/app/achievements')
  ) {
    return 'ranks';
  }
  if (
    pathname.startsWith('/app/profile') ||
    pathname.startsWith('/app/users')
  ) {
    return 'profile';
  }
  if (pathname === '/app' || pathname.startsWith('/app/dashboard')) {
    return 'dashboard';
  }
  return 'system';
}

export function SectionBackdrop() {
  const { pathname } = useLocation();
  const section = resolveSection(pathname);

  return (
    <div
      aria-hidden
      className={`section-backdrop section-backdrop--${section} pointer-events-none fixed inset-0 -z-10 transition-colors duration-500`}
    >
      <span className="section-backdrop__grid" />
      <span className="section-backdrop__beam section-backdrop__beam--left" />
      <span className="section-backdrop__beam section-backdrop__beam--right" />
      <span className="section-backdrop__texture" />
    </div>
  );
}
