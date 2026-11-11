import { motion } from 'framer-motion';
import {
  ArrowRight,
  Award,
  Coins,
  Gamepad2,
  Shield,
  Sparkles,
  Swords,
  Trophy,
  Users,
} from 'lucide-react';
import { Link } from 'react-router-dom';

import { GameCard } from '@/components/games/GameCard';
import { Logo } from '@/components/layout/Logo';
import { PlayerCard } from '@/components/cards/PlayerCard';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { GAME_META, GAME_ORDER } from '@/constants/games';
import { useDocumentTitle } from '@/hooks/useDocumentTitle';
import { useAuthStore } from '@/stores/authStore';
import type { CardSnapshot } from '@/types/api';

const SAMPLE_CARD: CardSnapshot = {
  card_id: 'showcase-mbappe',
  card_name: 'Mbappe Base',
  player_id: 'showcase-mbappe',
  player_name: 'K. Mbappe',
  player_full_name: 'Kylian Mbappe',
  nationality: 'France',
  position: 'ST',
  club: 'Real Madrid',
  league: 'La Liga',
  rarity: 'legend',
  overall_rating: 91,
  photo_url: '/media/players/ea-231747.webp',
  stats: {
    pace: 97,
    shooting: 90,
    passing: 80,
    dribbling: 92,
    defending: 36,
    physical: 78,
    overall_rating: 91,
  },
};

const LEAGUE_TICKER = [
  'Premier League',
  'La Liga',
  'Serie A',
  'Bundesliga',
  'Ligue 1',
  'Eredivisie',
  'Saudi Pro League',
  'MLS',
  'Super Lig',
  'Primeira Liga',
];

const FEATURES = [
  {
    icon: Gamepad2,
    title: 'Шесть мини-игр',
    text: 'Draft, Guess the Player, Penalty, Tiki-Taka-Toe, Higher or Lower и Mystery Player.',
  },
  {
    icon: Shield,
    title: 'Коллекция и клуб',
    text: 'Открывайте паки, собирайте карточки и создавайте состав мечты по игровым схемам.',
  },
  {
    icon: Swords,
    title: 'PvP-дуэли',
    text: 'Быстрый матч или игра с другом по коду комнаты: пенальти и футбольная викторина.',
  },
  {
    icon: Trophy,
    title: 'Рейтинг и задания',
    text: 'ELO-рейтинг, таблицы лидеров, ежедневные квесты и достижения с наградами.',
  },
];

export default function HomePage() {
  useDocumentTitle('Футбольная игровая платформа');
  const token = useAuthStore((state) => state.accessToken);
  const primaryTo = token ? '/app/dashboard' : '/register';

  return (
    <div className="relative min-h-screen overflow-hidden">
      <div className="pointer-events-none absolute inset-0 grid-pattern opacity-30" />
      <div className="pointer-events-none absolute -top-40 left-1/4 h-96 w-96 rounded-full bg-accent-primary/15 blur-3xl" />
      <div className="pointer-events-none absolute -right-32 top-40 h-96 w-96 rounded-full bg-blue/10 blur-3xl" />

      <header className="relative z-10 mx-auto flex h-20 w-full max-w-[1680px] items-center justify-between px-4 sm:px-6 lg:px-10 xl:px-12">
        <Logo />
        <nav className="hidden items-center gap-6 text-sm text-text-secondary md:flex">
          <a href="#features" className="transition-colors hover:text-text-primary">
            Возможности
          </a>
          <a href="#games" className="transition-colors hover:text-text-primary">
            Игры
          </a>
          <a href="#about" className="transition-colors hover:text-text-primary">
            О платформе
          </a>
        </nav>
        <div className="flex items-center gap-2">
          {token ? (
            <Link to="/app/dashboard">
              <Button size="sm">В игру</Button>
            </Link>
          ) : (
            <>
              <Link to="/login">
                <Button size="sm" variant="ghost">
                  Войти
                </Button>
              </Link>
              <Link to="/register" className="hidden sm:block">
                <Button size="sm">Начать</Button>
              </Link>
            </>
          )}
        </div>
      </header>

      <main className="relative z-10">
        <section className="hero-stadium noise-overlay relative">
          <div className="pointer-events-none absolute inset-0 bg-gradient-to-r from-bg-primary/90 via-bg-primary/35 to-transparent" />
          <div className="pointer-events-none absolute inset-x-0 bottom-0 h-40 bg-gradient-to-t from-bg-primary to-transparent" />
          <div className="pointer-events-none absolute left-1/4 top-0 h-80 w-80 rounded-full bg-accent-primary/15 blur-3xl animate-spotlight" />
          <div className="relative mx-auto grid w-full max-w-[1680px] items-center gap-10 px-4 pb-28 pt-10 sm:px-6 lg:grid-cols-[1.08fr_0.92fr] lg:px-10 lg:pb-24 lg:pt-16 xl:px-12">
          <div>
            <Badge variant="success" dot>
              MVP v1.0 · Football Gaming Platform
            </Badge>
            <h1 className="mt-5 font-display text-4xl font-extrabold leading-[1.05] text-text-primary sm:text-5xl lg:text-6xl">
              Футбол, карточки
              <span className="text-gradient"> и азарт</span> в одной арене
            </h1>
            <p className="mt-5 max-w-xl text-base leading-relaxed text-text-secondary sm:text-lg">
              Играйте в шесть футбольных мини-игр, открывайте паки, собирайте
              коллекцию карточек, создавайте клуб и сражайтесь с другими
              игроками в PvP.
            </p>
            <div className="mt-7 flex flex-col gap-3 sm:flex-row">
              <Link to={primaryTo}>
                <Button size="lg" rightIcon={<ArrowRight className="h-4 w-4" />}>
                  {token ? 'Продолжить игру' : 'Создать аккаунт'}
                </Button>
              </Link>
              <Link to={token ? '/app/games' : '/login'}>
                <Button size="lg" variant="secondary" leftIcon={<Gamepad2 className="h-4 w-4" />}>
                  {token ? 'К мини-играм' : 'Уже есть аккаунт'}
                </Button>
              </Link>
            </div>
            <div className="mt-9 grid max-w-lg grid-cols-3 gap-3">
              {[
                { icon: Gamepad2, value: '6', label: 'мини-игр' },
                { icon: Users, value: 'PvP', label: 'дуэли 1×1' },
                { icon: Coins, value: '1000', label: 'стартовых монет' },
              ].map((item) => (
                <div
                  key={item.label}
                  className="rounded-2xl border border-border bg-bg-card/60 px-3 py-3 backdrop-blur"
                >
                  <item.icon className="mb-2 h-4 w-4 text-accent-primary" />
                  <p className="font-display text-xl font-extrabold text-text-primary">
                    {item.value}
                  </p>
                  <p className="text-[11px] text-text-muted">{item.label}</p>
                </div>
              ))}
            </div>
          </div>

          <div className="relative mx-auto w-full max-w-xl">
            <div className="absolute inset-8 rounded-full bg-accent-primary/15 blur-3xl" />
            <motion.div
              initial={{ opacity: 0, y: 24, rotate: -4 }}
              animate={{ opacity: 1, y: 0, rotate: -6 }}
              transition={{ duration: 0.7 }}
              className="absolute left-0 top-10 w-[clamp(10rem,14vw,15rem)] opacity-90 sm:top-14"
            >
              <PlayerCard
                card={{
                  ...SAMPLE_CARD,
                  card_id: 'showcase-bellingham',
                  player_name: 'J. Bellingham',
                  player_full_name: 'Jude Bellingham',
                  nationality: 'England',
                  position: 'CAM',
                  club: 'Real Madrid',
                  rarity: 'legend',
                  overall_rating: 90,
                  photo_url: '/media/players/ea-252371.webp',
                  stats: {
                    pace: 84,
                    shooting: 86,
                    passing: 90,
                    dribbling: 92,
                    defending: 72,
                    physical: 88,
                    overall_rating: 90,
                  },
                }}
                size="sm"
              />
            </motion.div>
            <motion.div
              initial={{ opacity: 0, y: 24, rotate: 4 }}
              animate={{ opacity: 1, y: 0, rotate: 5 }}
              transition={{ duration: 0.7, delay: 0.12 }}
              className="relative z-10 ml-auto w-[clamp(13rem,18vw,20rem)] animate-float"
            >
              <PlayerCard card={SAMPLE_CARD} size="lg" />
            </motion.div>
            <motion.div
              initial={{ opacity: 0, scale: 0.8 }}
              animate={{ opacity: 1, scale: 1 }}
              transition={{ delay: 0.35 }}
              className="absolute -bottom-4 left-6 z-20 flex items-center gap-2 rounded-2xl border border-border bg-bg-card px-4 py-3 shadow-2xl"
            >
              <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-gold/15 text-gold">
                <Sparkles className="h-5 w-5" />
              </span>
              <div>
                <p className="text-[10px] uppercase tracking-wide text-text-muted">
                  Pack opening
                </p>
                <p className="text-sm font-bold text-text-primary">
                  Legendary выпал!
                </p>
              </div>
            </motion.div>
          </div>
          </div>
        </section>

        <div className="relative overflow-hidden bg-bg-secondary/50 py-3">
          <div className="pointer-events-none absolute inset-y-0 left-0 z-10 w-24 bg-gradient-to-r from-bg-secondary/50 to-transparent" />
          <div className="pointer-events-none absolute inset-y-0 right-0 z-10 w-24 bg-gradient-to-l from-bg-secondary/50 to-transparent" />
          <div className="flex w-max animate-marquee items-center gap-8 text-[10px] font-bold uppercase tracking-[0.28em] text-white/35">
            {[...LEAGUE_TICKER, ...LEAGUE_TICKER].map((league, index) => (
              <span key={`${league}-${index}`} className="flex items-center gap-8">
                {league}
                <span className="h-1 w-1 rounded-full bg-accent-primary/60" />
              </span>
            ))}
          </div>
        </div>

        <section id="features" className="bg-bg-secondary/50 py-16">
          <div className="mx-auto w-full max-w-[1680px] px-4 sm:px-6 lg:px-10 xl:px-12">
            <div className="max-w-2xl">
              <p className="text-[11px] font-bold uppercase tracking-[0.2em] text-accent-primary">
                Возможности
              </p>
              <h2 className="mt-2 text-3xl font-extrabold text-text-primary">
                Всё для футбольного прогресса
              </h2>
              <p className="mt-3 text-sm text-text-secondary">
                Платформа объединяет игровые режимы, карточную коллекцию,
                экономику и соревновательную систему с честным серверным
                расчётом результатов.
              </p>
            </div>
            <div className="mt-8 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
              {FEATURES.map((feature, index) => (
                <motion.div
                  key={feature.title}
                  initial={{ opacity: 0, y: 16 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ delay: index * 0.06 }}
                  className="premium-panel rounded-2xl p-5 transition-transform hover:-translate-y-0.5"
                >
                  <span className="flex h-11 w-11 items-center justify-center rounded-xl border border-accent-primary/20 bg-accent-primary/10 text-accent-primary">
                    <feature.icon className="h-5 w-5" />
                  </span>
                  <h3 className="mt-4 text-base font-bold text-text-primary">
                    {feature.title}
                  </h3>
                  <p className="mt-1.5 text-sm leading-relaxed text-text-secondary">
                    {feature.text}
                  </p>
                </motion.div>
              ))}
            </div>
          </div>
        </section>

        <section id="games" className="py-16">
          <div className="mx-auto w-full max-w-[1680px] px-4 sm:px-6 lg:px-10 xl:px-12">
            <div className="flex flex-wrap items-end justify-between gap-4">
              <div>
                <p className="text-[11px] font-bold uppercase tracking-[0.2em] text-accent-primary">
                  Игровые режимы
                </p>
                <h2 className="mt-2 text-3xl font-extrabold text-text-primary">
                  Шесть способов проверить себя
                </h2>
              </div>
              <Link to={primaryTo}>
                <Button variant="secondary" rightIcon={<ArrowRight className="h-4 w-4" />}>
                  Открыть игры
                </Button>
              </Link>
            </div>
            <div className="mt-8 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
              {GAME_ORDER.map((code, index) => (
                <motion.div
                  key={code}
                  initial={{ opacity: 0, y: 18 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ delay: index * 0.04 }}
                  className="h-full"
                >
                  <GameCard
                    code={code}
                    to={token ? GAME_META[code].route : '/register'}
                    compact
                    className="h-full"
                  />
                </motion.div>
              ))}
            </div>
          </div>
        </section>

        <section id="about" className="pb-20">
          <div className="mx-auto w-full max-w-[1680px] px-4 sm:px-6 lg:px-10 xl:px-12">
            <div className="relative overflow-hidden rounded-3xl border border-border bg-gradient-to-r from-bg-card via-bg-secondary to-bg-card px-6 py-10 sm:px-10">
              <div className="pointer-events-none absolute right-0 top-0 h-64 w-64 rounded-full bg-accent-primary/10 blur-3xl" />
              <div className="relative flex flex-col items-start justify-between gap-6 lg:flex-row lg:items-center">
                <div className="max-w-xl">
                  <div className="flex items-center gap-2 text-accent-primary">
                    <Award className="h-5 w-5" />
                    <span className="text-xs font-bold uppercase tracking-[0.18em]">
                      Начни прямо сейчас
                    </span>
                  </div>
                  <h2 className="mt-3 text-2xl font-extrabold text-text-primary sm:text-3xl">
                    Стартовый баланс, карточки и рейтинг уже ждут
                  </h2>
                  <p className="mt-2 text-sm text-text-secondary">
                    Создайте аккаунт, получите стартовые награды и откройте
                    первый пак. Все игровые результаты рассчитываются на сервере.
                  </p>
                </div>
                <Link to={primaryTo}>
                  <Button size="lg" rightIcon={<ArrowRight className="h-4 w-4" />}>
                    {token ? 'В личный кабинет' : 'Зарегистрироваться'}
                  </Button>
                </Link>
              </div>
            </div>
          </div>
        </section>
      </main>

      <footer className="relative z-10 border-t border-border py-8">
        <div className="mx-auto flex w-full max-w-[1680px] flex-col items-center justify-between gap-4 px-4 sm:flex-row sm:px-6 lg:px-10 xl:px-12">
          <Logo />
          <p className="text-xs text-text-muted">
            © {new Date().getFullYear()} Football Arena. MVP v1.0
          </p>
          <div className="flex items-center gap-4 text-xs text-text-muted">
            <span>Правила</span>
            <span>Конфиденциальность</span>
            <span>Поддержка</span>
          </div>
        </div>
        <p className="mx-auto mt-6 w-full max-w-[1680px] px-4 text-center text-[10px] leading-relaxed text-text-muted/60 sm:px-6 lg:px-10 xl:px-12">
          Фото:{' '}
          <a
            href="https://commons.wikimedia.org/wiki/File:Camp_Nou_FC_Barcelona_-_Llevant_27_Abril_2019.jpg"
            target="_blank"
            rel="noreferrer"
            className="underline decoration-white/20 underline-offset-2 transition-colors hover:text-text-secondary"
          >
            Camp Nou — Mtorresg76
          </a>{' '}
          (CC BY-SA 4.0) ·{' '}
          <a
            href="https://commons.wikimedia.org/wiki/File:FWC_2018_-_Group_D_-_ARG_v_ISL_-_Messi_penalty_kick.jpg"
            target="_blank"
            rel="noreferrer"
            className="underline decoration-white/20 underline-offset-2 transition-colors hover:text-text-secondary"
          >
            Penalty — Voltmetro
          </a>{' '}
          (CC BY-SA 4.0) ·{' '}
          <a
            href="https://commons.wikimedia.org/wiki/File:Number_10_Jersey.JPG"
            target="_blank"
            rel="noreferrer"
            className="underline decoration-white/20 underline-offset-2 transition-colors hover:text-text-secondary"
          >
            Number 10 — Neogeolegend
          </a>{' '}
          (CC BY-SA 3.0) / Wikimedia Commons
          <span className="mt-1 block">
            Эмблемы клубов и лиг: Wikipedia / Wikimedia Commons
          </span>
        </p>
      </footer>
    </div>
  );
}
