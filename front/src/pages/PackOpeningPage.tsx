import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { AnimatePresence, motion } from 'framer-motion';
import {
  ArrowLeft,
  ArrowRight,
  Coins,
  PackageOpen,
  ShieldCheck,
  SkipForward,
  Sparkles,
  Wallet,
} from 'lucide-react';
import { useEffect, useRef, useState } from 'react';
import { Link, useParams } from 'react-router-dom';

import { PlayerCard } from '@/components/cards/PlayerCard';
import { CoinBalance } from '@/components/economy/CoinBalance';
import { PackCardReveal } from '@/components/packs/PackCardReveal';
import { PackWalkoutReveal } from '@/components/packs/PackWalkoutReveal';
import { ErrorState } from '@/components/ui/ErrorState';
import { LoadingScreen } from '@/components/feedback/LoadingScreen';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { useDocumentTitle } from '@/hooks/useDocumentTitle';
import { newIdempotencyKey, packService } from '@/services/packService';
import { playSfx } from '@/services/soundService';
import { notify } from '@/stores/notificationStore';
import { useWalletStore } from '@/stores/walletStore';
import type { PackOpenResult } from '@/types/api';
import { errorMessage } from '@/utils/errors';
import { formatNumber } from '@/utils/format';
import { RARITY_ORDER, rarityStyle } from '@/utils/rarity';

type Phase = 'idle' | 'opening' | 'rarity' | 'sequence' | 'reveal';

export default function PackOpeningPage() {
  const { packId = '' } = useParams();
  useDocumentTitle('Открытие пака');
  const queryClient = useQueryClient();
  const balance = useWalletStore((state) => state.balance);
  const known = useWalletStore((state) => state.known);
  const setBalance = useWalletStore((state) => state.setBalance);
  const [idempotencyKey, setIdempotencyKey] = useState(() => newIdempotencyKey());
  const [result, setResult] = useState<PackOpenResult | null>(null);
  const [phase, setPhase] = useState<Phase>('idle');
  const [sequenceIndex, setSequenceIndex] = useState(0);
  const timers = useRef<number[]>([]);
  const skipRequested = useRef(false);
  const lastPhase = useRef<Phase>('idle');

  useEffect(() => {
    return () => {
      timers.current.forEach((timer) => window.clearTimeout(timer));
    };
  }, []);

  useEffect(() => {
    if (lastPhase.current === phase) {
      return;
    }
    lastPhase.current = phase;
    if (phase === 'opening') {
      playSfx('packOpen');
    } else if (phase === 'rarity') {
      playSfx('packRise');
    } else if (phase === 'reveal' && result) {
      const rank = Math.max(
        ...result.cards.map((card) => RARITY_ORDER.indexOf(card.card.rarity)),
      );
      playSfx(
        rank >= 4
          ? 'legendaryReveal'
          : rank >= 3
            ? 'rareReveal'
            : 'cardReveal',
      );
    }
  }, [phase, result]);

  const schedule = (callback: () => void, delay: number) => {
    const timer = window.setTimeout(callback, delay);
    timers.current.push(timer);
  };

  const clearTimers = () => {
    timers.current.forEach((timer) => window.clearTimeout(timer));
    timers.current = [];
  };

  const packQuery = useQuery({
    queryKey: ['packs', packId],
    queryFn: () => packService.detail(packId),
    enabled: Boolean(packId),
  });
  const pack = packQuery.data;

  const openMutation = useMutation({
    mutationFn: () => packService.open(packId, idempotencyKey),
    onMutate: () => {
      clearTimers();
      skipRequested.current = false;
      setPhase('opening');
    },
    onSuccess: (data) => {
      setResult(data);
      setBalance(data.balance);
      setIdempotencyKey(newIdempotencyKey());
      queryClient.invalidateQueries({ queryKey: ['collection'] });
      queryClient.invalidateQueries({ queryKey: ['packs', 'history'] });
      queryClient.invalidateQueries({ queryKey: ['users', 'me'] });
      queryClient.invalidateQueries({ queryKey: ['quests'] });
      queryClient.invalidateQueries({ queryKey: ['achievements'] });
      const best = [...data.cards].sort(
        (a, b) => b.card.overall_rating - a.card.overall_rating,
      )[0];
      const walkoutCard = data.walkout
        ? data.cards.find((card) => card.id === data.walkout_card_id)
        : null;
      if (walkoutCard) {
        notify.success(
          'Walkout!',
          `${walkoutCard.card.player_full_name} · ${walkoutCard.card.overall_rating} OVR`,
        );
      } else {
        notify.success(
          'Пак открыт!',
          best
            ? `Лучшая карточка: ${best.card.player_full_name} (${best.card.overall_rating})`
            : undefined,
        );
      }
      setSequenceIndex(0);
      if (skipRequested.current) {
        setPhase('reveal');
      } else {
        schedule(() => setPhase('rarity'), 1450);
        schedule(() => {
          setSequenceIndex(0);
          setPhase('sequence');
        }, 3050);
      }
    },
    onError: (error) => {
      setPhase('idle');
      notify.error('Не удалось открыть пак', errorMessage(error));
    },
  });

  if (packQuery.isLoading) {
    return <LoadingScreen label="Загружаем пак..." />;
  }
  if (packQuery.isError || !pack) {
    return (
      <ErrorState
        error={packQuery.error ?? new Error('Пак не найден')}
        onRetry={() => packQuery.refetch()}
      />
    );
  }

  const enough = !known || balance >= pack.price;
  const topRarity = pack.probabilities
    .slice()
    .sort((a, b) => b.probability - a.probability)[0]?.rarity;
  const accent = topRarity ? rarityStyle(topRarity) : rarityStyle('common');

  const bestCard = result
    ? [...result.cards].sort((a, b) => {
        const rarityDelta =
          RARITY_ORDER.indexOf(b.card.rarity) -
          RARITY_ORDER.indexOf(a.card.rarity);
        return (
          rarityDelta ||
          b.card.overall_rating - a.card.overall_rating
        );
      })[0]
    : null;
  const bestRarity = bestCard ? rarityStyle(bestCard.card.rarity) : accent;
  const bestRarityRank = bestCard
    ? RARITY_ORDER.indexOf(bestCard.card.rarity)
    : 0;
  const otherCards = result
    ? result.cards.filter((card) => card.id !== bestCard?.id)
    : [];

  const skip = () => {
    clearTimers();
    skipRequested.current = true;
    if (result) {
      setPhase('reveal');
    }
  };

  const startSequence = () => {
    clearTimers();
    setSequenceIndex(0);
    setPhase('sequence');
  };

  const advanceSequence = () => {
    if (!result) {
      return;
    }
    if (sequenceIndex >= result.cards.length - 1) {
      setPhase('reveal');
      return;
    }
    setSequenceIndex((index) => index + 1);
  };

  const openAgain = () => {
    setResult(null);
    setPhase('idle');
    setSequenceIndex(0);
    openMutation.mutate();
  };

  const currentSequenceCard =
    result?.cards[Math.min(sequenceIndex, result.cards.length - 1)] ?? null;

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <Link
          to="/app/shop/packs"
          className="inline-flex items-center gap-2 text-sm text-text-secondary transition-colors hover:text-text-primary"
        >
          <ArrowLeft className="h-4 w-4" />
          Назад в магазин
        </Link>
        <CoinBalance showLabel />
      </div>

      {phase !== 'reveal' || !result ? (
        <div
          className={
            phase === 'sequence'
              ? 'grid gap-5'
              : 'grid gap-5 lg:grid-cols-[1.35fr_0.65fr]'
          }
        >
          {/* Immersive pack stage */}
          <div className="tunnel-banner noise-overlay relative flex min-h-[560px] flex-col items-center justify-center overflow-hidden rounded-[2rem] border border-white/10 p-6 text-center">
            <div className="pointer-events-none absolute inset-0 bg-gradient-to-b from-bg-primary/20 via-bg-primary/55 to-bg-primary/95" />
            <div className="pointer-events-none absolute inset-0 pack-rays animate-rays opacity-25" />
            <div
              className="pointer-events-none absolute left-1/2 top-1/2 h-[26rem] w-[26rem] -translate-x-1/2 -translate-y-1/2 rounded-full opacity-40 blur-3xl"
              style={{ background: accent.accent }}
            />

            <AnimatePresence mode="wait">
              {phase === 'idle' ? (
                <motion.div
                  key="idle"
                  initial={{ opacity: 0, y: 18 }}
                  animate={{ opacity: 1, y: 0 }}
                  exit={{ opacity: 0, scale: 0.94 }}
                  className="relative flex flex-col items-center"
                >
                  <Badge className="border-white/20 bg-black/40 text-white backdrop-blur" dot>
                    Пак готов к открытию
                  </Badge>

                  <motion.div
                    whileHover={{ y: -6, rotate: -1.5, scale: 1.02 }}
                    transition={{ type: 'spring', stiffness: 240, damping: 18 }}
                    className="group relative mt-8"
                  >
                    <div className="pointer-events-none absolute inset-0 -z-10 scale-110 rounded-[2rem] bg-white/5 blur-2xl" />
                    <div
                      className="relative flex h-64 w-48 flex-col items-center justify-center overflow-hidden rounded-2xl border border-white/25 p-4 shadow-[0_40px_80px_-30px_rgba(0,0,0,0.9)] sm:h-72 sm:w-56"
                      style={{ background: accent.surface }}
                    >
                      <div className="absolute inset-0 grid-pattern opacity-30" />
                      <div className="card-sheen absolute inset-y-0 -left-1/3 w-2/3" />
                      <div className="foil absolute inset-0" />
                      <div className="absolute inset-x-4 top-4 flex items-center justify-between text-[9px] font-bold uppercase tracking-[0.2em] text-white/60">
                        <span>Football Arena</span>
                        <span>{pack.cards_count} cards</span>
                      </div>
                      <Sparkles className="relative h-14 w-14 text-white/90 drop-shadow" />
                      <span className="relative mt-3 font-display text-lg font-extrabold uppercase tracking-[0.14em] text-white">
                        {pack.name}
                      </span>
                      <span className="relative mt-1 text-[10px] uppercase tracking-[0.22em] text-white/55">
                        Premium pack
                      </span>
                      <div className="absolute inset-x-4 bottom-4 h-px bg-gradient-to-r from-transparent via-white/50 to-transparent" />
                    </div>
                    <div className="pointer-events-none absolute -inset-6 -z-10 rounded-[3rem] border border-white/10 opacity-0 blur-sm transition-opacity group-hover:opacity-100" />
                  </motion.div>

                  <h1 className="relative mt-8 font-display text-3xl font-extrabold text-white">
                    {pack.name}
                  </h1>
                  <p className="relative mt-2 max-w-md text-sm text-text-secondary">
                    {pack.description ?? 'Внутри — карточки футболистов разной редкости.'}
                  </p>
                  <div className="relative mt-4 flex flex-wrap justify-center gap-1.5">
                    <Badge className="border-white/20 bg-black/35 text-white/80">
                      {pack.category}
                    </Badge>
                    {pack.min_rarity && (
                      <Badge
                        className={rarityStyle(pack.min_rarity).chip}
                      >
                        Мин. {rarityStyle(pack.min_rarity).label}
                      </Badge>
                    )}
                    {pack.purchase_limit_per_user && (
                      <Badge className="border-gold/30 bg-gold/10 text-gold">
                        Лимит {pack.purchase_limit_per_user}{' '}
                        {pack.purchase_limit_period === 'daily'
                          ? 'в день'
                          : pack.purchase_limit_period === 'weekly'
                            ? 'в неделю'
                            : 'всего'}
                      </Badge>
                    )}
                    {pack.walkout_min_rarity && (
                      <Badge className="border-white/20 bg-black/35 text-white/70">
                        Walkout: {rarityStyle(pack.walkout_min_rarity).label}
                      </Badge>
                    )}
                  </div>
                  <Button
                    size="lg"
                    className="relative mt-6"
                    sound={false}
                    disabled={!enough}
                    loading={openMutation.isPending}
                    onClick={() => openMutation.mutate()}
                    leftIcon={<PackageOpen className="h-4 w-4" />}
                  >
                    {enough ? 'Открыть пак' : 'Недостаточно монет'}
                  </Button>
                  <p className="relative mt-3 text-[11px] text-white/40">
                    Результат определяется сервером до начала анимации.
                  </p>
                </motion.div>
              ) : phase === 'opening' ? (
                <motion.div
                  key="opening"
                  initial={{ opacity: 0 }}
                  animate={{ opacity: 1 }}
                  exit={{ opacity: 0 }}
                  className="relative flex flex-col items-center"
                >
                  <div
                    className="pointer-events-none absolute left-1/2 top-1/2 h-80 w-80 -translate-x-1/2 -translate-y-1/2 rounded-full animate-rarity-burst"
                    style={{ background: `radial-gradient(circle, ${accent.accent}80, transparent 65%)` }}
                  />
                  <motion.div
                    animate={{
                      scale: [1, 1.06, 1.12, 1.18],
                      rotate: [0, -2, 2, 0],
                    }}
                    transition={{ duration: 1.4, ease: 'easeInOut' }}
                    className="relative flex h-64 w-48 items-center justify-center rounded-2xl border border-white/30 sm:h-72 sm:w-56 animate-pack-charge"
                    style={{ background: accent.surface }}
                  >
                    <div className="absolute inset-0 grid-pattern opacity-30" />
                    <div className="foil absolute inset-0" />
                    <div
                      className="absolute inset-0 animate-pulse rounded-2xl"
                      style={{ boxShadow: `0 0 90px 20px ${accent.accent}55` }}
                    />
                    <PackageOpen className="relative h-20 w-20 text-white drop-shadow" />
                  </motion.div>
                  <p className="relative mt-8 animate-pulse font-display text-lg font-bold text-white">
                    Вскрываем пак...
                  </p>
                  <p className="relative mt-1 text-xs text-white/50">
                    Определяем редкость карточек
                  </p>
                  <button
                    type="button"
                    onClick={skip}
                    className="relative mt-6 inline-flex items-center gap-1.5 rounded-full border border-white/15 bg-black/30 px-3 py-1.5 text-xs font-semibold text-white/70 backdrop-blur transition-colors hover:text-white"
                  >
                    <SkipForward className="h-3.5 w-3.5" />
                    Пропустить анимацию
                  </button>
                </motion.div>
              ) : phase === 'rarity' ? (
                <motion.div
                  key="rarity"
                  initial={{ opacity: 0, scale: 0.9 }}
                  animate={{ opacity: 1, scale: 1 }}
                  exit={{ opacity: 0, scale: 1.1 }}
                  className="relative flex flex-col items-center text-center"
                >
                  <div
                    className="pointer-events-none absolute left-1/2 top-1/2 h-[30rem] w-[30rem] -translate-x-1/2 -translate-y-1/2 rounded-full blur-3xl animate-breathe"
                    style={{ background: `${bestRarity.accent}55` }}
                  />
                  <div className="pointer-events-none absolute inset-0 pack-rays animate-rays opacity-30" />
                  <motion.div
                    initial={{ scale: 0.4, rotate: -18, opacity: 0 }}
                    animate={{ scale: 1, rotate: 0, opacity: 1 }}
                    transition={{ type: 'spring', stiffness: 180, damping: 14 }}
                    className="relative flex h-28 w-28 items-center justify-center rounded-3xl border"
                    style={{
                      borderColor: `${bestRarity.accent}88`,
                      background: `radial-gradient(circle at 40% 30%, ${bestRarity.accent}55, ${bestRarity.accent}10 60%, transparent)`,
                      boxShadow: `0 0 70px 12px ${bestRarity.accent}44`,
                    }}
                  >
                    <Sparkles className="h-12 w-12 text-white" />
                  </motion.div>
                  <p className="relative mt-6 text-[10px] font-bold uppercase tracking-[0.3em] text-white/50">
                    Редкость определена
                  </p>
                  <p
                    className="relative mt-2 font-display text-4xl font-extrabold uppercase tracking-tight text-white"
                    style={{ textShadow: `0 0 40px ${bestRarity.accent}` }}
                  >
                    {bestRarity.label}
                  </p>
                  <p className="relative mt-2 text-sm text-white/55">
                    {bestCard
                      ? `${bestCard.card.player_full_name} · ${bestCard.card.overall_rating} OVR`
                      : 'Карточки готовы'}
                  </p>
                  <Button
                    size="lg"
                    className="relative mt-7"
                    onClick={startSequence}
                    leftIcon={<Sparkles className="h-4 w-4" />}
                  >
                    Показать карточки
                  </Button>
                </motion.div>
              ) : phase === 'sequence' && result && currentSequenceCard ? (
                <motion.div
                  key="sequence"
                  initial={{ opacity: 0 }}
                  animate={{ opacity: 1 }}
                  exit={{ opacity: 0 }}
                  className="relative flex w-full flex-col items-center"
                >
                  {currentSequenceCard.id === result.walkout_card_id ? (
                    <PackWalkoutReveal
                      card={currentSequenceCard}
                      reason={result.walkout_reason}
                      onDone={advanceSequence}
                    />
                  ) : (
                    <PackCardReveal
                      card={currentSequenceCard}
                      onNext={advanceSequence}
                      isLast={sequenceIndex >= result.cards.length - 1}
                      index={sequenceIndex}
                      total={result.cards.length}
                    />
                  )}
                  <button
                    type="button"
                    onClick={() => setPhase('reveal')}
                    className="relative mt-4 inline-flex items-center gap-1.5 text-[11px] font-semibold text-white/45 hover:text-white"
                  >
                    Показать все карточки
                  </button>
                </motion.div>
              ) : null}
            </AnimatePresence>
          </div>

          {/* Details */}
          {phase !== 'sequence' && (
          <div className="space-y-4 rounded-3xl border border-border bg-bg-card p-5">
            <div>
              <p className="text-[10px] uppercase tracking-[0.18em] text-text-muted">
                Стоимость
              </p>
              <p className="mt-1 flex items-center gap-2 font-score text-3xl font-extrabold text-gold">
                <Coins className="h-6 w-6" />
                {formatNumber(pack.price)}
              </p>
            </div>
            <div className="flex items-center justify-between rounded-xl border border-border bg-bg-secondary px-3 py-2.5 text-xs">
              <span className="flex items-center gap-1.5 text-text-secondary">
                <Wallet className="h-3.5 w-3.5" />
                Баланс
              </span>
              <span className="font-score font-bold text-text-primary">
                {known ? formatNumber(balance) : '—'}
              </span>
            </div>
            {!enough && (
              <p className="text-center text-xs text-red">
                Не хватает {formatNumber(pack.price - balance)} монет. Сыграйте в
                мини-игру или выполните задания.
              </p>
            )}
            <div className="space-y-1.5 border-t border-border pt-4">
              <p className="text-xs font-semibold text-text-primary">
                Редкости в паке
              </p>
              {pack.probabilities.map((probability) => {
                const style = rarityStyle(probability.rarity);
                return (
                  <div
                    key={probability.rarity}
                    className="flex items-center justify-between gap-2 text-xs"
                  >
                    <Badge className={style.chip}>{style.label}</Badge>
                    <div className="flex items-center gap-2">
                      <span className="h-1.5 w-16 overflow-hidden rounded-full bg-bg-hover">
                        <span
                          className="block h-full rounded-full"
                          style={{
                            width: `${Math.min(100, probability.probability)}%`,
                            background: style.accent,
                          }}
                        />
                      </span>
                      <span className="w-10 text-right font-score text-text-secondary">
                        {probability.probability}%
                      </span>
                    </div>
                  </div>
                );
              })}
            </div>
            <div className="space-y-2 border-t border-border pt-4 text-[11px]">
              <div className="flex items-center justify-between">
                <span className="text-text-muted">Категория</span>
                <span className="font-semibold text-text-primary">
                  {pack.category}
                </span>
              </div>
              {pack.min_rarity && (
                <div className="flex items-center justify-between">
                  <span className="text-text-muted">Минимальная редкость</span>
                  <span className="font-semibold text-text-primary">
                    {rarityStyle(pack.min_rarity).label}
                  </span>
                </div>
              )}
              {pack.walkout_min_rarity && (
                <div className="flex items-center justify-between">
                  <span className="text-text-muted">Walkout с редкости</span>
                  <span className="font-semibold text-text-primary">
                    {rarityStyle(pack.walkout_min_rarity).label}
                  </span>
                </div>
              )}
              {pack.purchase_limit_per_user && (
                <div className="flex items-center justify-between">
                  <span className="text-text-muted">Лимит покупки</span>
                  <span className="font-semibold text-text-primary">
                    {pack.purchase_limit_per_user}{' '}
                    {pack.purchase_limit_period === 'daily'
                      ? 'в день'
                      : pack.purchase_limit_period === 'weekly'
                        ? 'в неделю'
                        : 'всего'}
                  </span>
                </div>
              )}
              {pack.special_names.length > 0 && (
                <div>
                  <p className="text-text-muted">Возможные спецверсии</p>
                  <p className="mt-1 font-semibold text-text-primary">
                    {pack.special_names.join(', ')}
                  </p>
                </div>
              )}
            </div>
            <div className="flex items-start gap-2 rounded-xl border border-accent-primary/20 bg-accent-primary/5 px-3 py-2.5 text-[11px] text-accent-primary">
              <ShieldCheck className="mt-0.5 h-3.5 w-3.5 shrink-0" />
              Результат и редкость определяются на сервере. Клиент только
              отображает полученные карточки.
            </div>
          </div>
          )}
        </div>
      ) : (
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          className="space-y-5"
        >
          <div className="relative overflow-hidden rounded-[2rem] border border-white/10">
            {bestRarityRank >= 4 && (
              <>
                <motion.div
                  initial={{ opacity: 0.85 }}
                  animate={{ opacity: 0 }}
                  transition={{ duration: 1.1, ease: 'easeOut' }}
                  className="pointer-events-none fixed inset-0 z-30"
                  style={{
                    background: `radial-gradient(circle at 50% 42%, ${bestRarity.accent}66, rgba(5,8,12,0.9) 72%)`,
                  }}
                  aria-hidden
                />
                <motion.div
                  initial={{ opacity: 0, scale: 0.9 }}
                  animate={{ opacity: [0, 0.9, 0], scale: [0.9, 1.1, 1.45] }}
                  transition={{ duration: 1.25, ease: 'easeOut' }}
                  className="pointer-events-none absolute inset-0 rounded-[2rem]"
                  style={{
                    background: `radial-gradient(circle at 50% 45%, #ffffff 0%, ${bestRarity.accent}66 30%, transparent 62%)`,
                  }}
                  aria-hidden
                />
              </>
            )}
            <div
              className="absolute inset-0"
              style={{
                background: `radial-gradient(90% 120% at 50% 0%, ${bestRarity.accent}38, transparent 62%), linear-gradient(180deg, rgba(10,15,22,0.2), rgba(10,15,22,0.98))`,
              }}
            />
            <div className="pointer-events-none absolute inset-0 pack-rays opacity-15" />
            <div className="relative flex flex-col items-center px-5 py-8 sm:py-10">
              <Badge
                className="border-white/20 bg-black/35 text-white backdrop-blur"
                dot
              >
                Пак открыт · {bestCard ? bestRarity.label : 'Результат'}
              </Badge>
              <h1 className="mt-3 font-display text-3xl font-extrabold text-white sm:text-4xl">
                {result.pack_name}
              </h1>
              <p className="mt-1 text-sm text-text-secondary">
                Потрачено {formatNumber(result.coins_spent)} монет · баланс{' '}
                {formatNumber(result.balance)}
              </p>
              <div className="mt-3 flex flex-wrap justify-center gap-1.5">
                <Badge className="border-white/20 bg-black/35 text-white/80">
                  {result.pack_category}
                </Badge>
                {result.min_rarity && (
                  <Badge className={rarityStyle(result.min_rarity).chip}>
                    Мин. {rarityStyle(result.min_rarity).label}
                  </Badge>
                )}
                {result.walkout && (
                  <Badge variant="gold">
                    <Sparkles className="h-3 w-3" />
                    Walkout
                  </Badge>
                )}
                {result.top_rarity && (
                  <Badge className={rarityStyle(result.top_rarity).chip}>
                    Топ: {rarityStyle(result.top_rarity).label}
                  </Badge>
                )}
              </div>

              {bestRarityRank >= 4 && (
                <motion.div
                  initial={{ opacity: 0, y: -10, scale: 0.94 }}
                  animate={{ opacity: 1, y: 0, scale: 1 }}
                  transition={{ delay: 0.2, type: 'spring', stiffness: 260, damping: 18 }}
                  className="relative z-20 mt-5 inline-flex items-center gap-2 rounded-full border px-4 py-1.5 text-[10px] font-extrabold uppercase tracking-[0.28em]"
                  style={{
                    borderColor: `${bestRarity.accent}88`,
                    color: bestRarity.accent,
                    background: 'rgba(0,0,0,0.45)',
                    boxShadow: `0 0 34px ${bestRarity.accent}55`,
                  }}
                >
                  <Sparkles className="h-3.5 w-3.5" />
                  Legendary pull
                </motion.div>
              )}

              {bestCard && (
                <div className="relative mt-8">
                  <div
                    className="pointer-events-none absolute inset-x-2 inset-y-0 rounded-full blur-3xl"
                    style={{ background: `${bestRarity.accent}55` }}
                  />
                  {bestRarityRank >= 3 && (
                    <div className="pointer-events-none absolute -inset-10 z-10">
                      <div
                        className="absolute inset-0 rounded-full border opacity-60 animate-breathe"
                        style={{
                          borderColor: `${bestRarity.accent}66`,
                          boxShadow: `0 0 70px 14px ${bestRarity.accent}33`,
                        }}
                      />
                      {Array.from({ length: 12 }).map((_, index) => (
                        <span
                          key={index}
                          className="cover-spark absolute h-1.5 w-1.5 rounded-full"
                          style={{
                            left: `${8 + ((index * 29) % 84)}%`,
                            top: `${6 + ((index * 41) % 88)}%`,
                            background: bestRarity.accent,
                            animationDelay: `${index * 0.18}s`,
                          }}
                        />
                      ))}
                      <span
                        className="absolute -top-3 left-1/2 -translate-x-1/2 rounded-full border px-2.5 py-0.5 text-[9px] font-extrabold uppercase tracking-[0.22em]"
                        style={{
                          borderColor: `${bestRarity.accent}88`,
                          color: bestRarity.accent,
                          background: 'rgba(0,0,0,0.5)',
                          boxShadow: `0 0 24px ${bestRarity.accent}44`,
                        }}
                      >
                        {bestRarityRank >= 4 ? 'Legendary pull' : 'Rare pull'}
                      </span>
                    </div>
                  )}
                  <motion.div
                    initial={{ opacity: 0, y: 40, rotateY: 80, scale: 0.85 }}
                    animate={{ opacity: 1, y: 0, rotateY: 0, scale: 1 }}
                    transition={{ type: 'spring', stiffness: 170, damping: 18 }}
                    className="relative w-48 sm:w-56"
                  >
                    <PlayerCard card={bestCard.card} size="md" />
                  </motion.div>
                  <div className="relative mt-4 text-center">
                    <p className="text-[10px] font-bold uppercase tracking-[0.22em] text-white/55">
                      {bestRarityRank >= 4 ? 'Топ-карточка пака' : 'Лучшая карточка'}
                    </p>
                    <p className="mt-1 text-sm font-semibold text-white">
                      {bestCard.card.player_full_name} ·{' '}
                      <span className="font-score text-gold">
                        {bestCard.card.overall_rating}
                      </span>
                    </p>
                  </div>
                </div>
              )}
            </div>
          </div>

          {otherCards.length > 0 && (
            <div className="rounded-3xl border border-border bg-bg-card p-4 sm:p-5">
              <div className="mb-3 flex items-center justify-between gap-2">
                <p className="text-sm font-bold text-text-primary">
                  Остальные карточки
                </p>
                <span className="text-xs text-text-muted">
                  {result.cards.length} всего
                </span>
              </div>
              <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-4 xl:grid-cols-5">
                {otherCards.map((userCard, index) => (
                  <motion.div
                    key={userCard.id}
                    initial={{ opacity: 0, y: 26, rotateY: 80 }}
                    animate={{ opacity: 1, y: 0, rotateY: 0 }}
                    transition={{
                      delay: 0.25 + index * 0.1,
                      type: 'spring',
                      stiffness: 220,
                      damping: 20,
                    }}
                  >
                    <PlayerCard
                      card={userCard.card}
                      size="sm"
                      badge={
                        <span className="rounded bg-black/30 px-1.5 py-0.5 text-[9px] font-bold uppercase text-white/70">
                          new
                        </span>
                      }
                    />
                  </motion.div>
                ))}
              </div>
            </div>
          )}

          <div className="flex flex-col gap-2 sm:flex-row sm:justify-center">
            <Button
              size="lg"
              sound={false}
              disabled={!enough}
              loading={openMutation.isPending}
              onClick={openAgain}
              leftIcon={<PackageOpen className="h-4 w-4" />}
            >
              Открыть ещё за {formatNumber(pack.price)}
            </Button>
            <Link to="/app/shop/packs">
              <Button size="lg" variant="secondary" fullWidth>
                В магазин
              </Button>
            </Link>
            <Link to="/app/club/collection">
              <Button
                size="lg"
                variant="ghost"
                fullWidth
                rightIcon={<ArrowRight className="h-4 w-4" />}
              >
                В коллекцию
              </Button>
            </Link>
            <Link to="/app/club/squad">
              <Button size="lg" variant="secondary" fullWidth>
                Использовать в составе
              </Button>
            </Link>
          </div>

          <div className="rounded-2xl border border-border bg-bg-card p-4 text-center text-xs text-text-secondary">
            Все карточки уже добавлены в вашу коллекцию на сервере.
          </div>
        </motion.div>
      )}
    </div>
  );
}
