import { useQuery } from '@tanstack/react-query';
import { motion } from 'framer-motion';
import { Archive, History, PackageOpen, ShoppingBag } from 'lucide-react';
import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';

import { CoinBalance } from '@/components/economy/CoinBalance';
import { PackCard } from '@/components/packs/PackCard';
import { Button } from '@/components/ui/Button';
import { EmptyState } from '@/components/ui/EmptyState';
import { ErrorState } from '@/components/ui/ErrorState';
import { PageHeader } from '@/components/ui/PageHeader';
import { Pagination } from '@/components/ui/Pagination';
import { Skeleton } from '@/components/ui/Skeleton';
import { Tabs } from '@/components/ui/Tabs';
import { useDocumentTitle } from '@/hooks/useDocumentTitle';
import { packService } from '@/services/packService';
import { useWalletStore } from '@/stores/walletStore';
import { formatDateTime, formatNumber } from '@/utils/format';

export default function ShopPage() {
  useDocumentTitle('Магазин паков');
  const navigate = useNavigate();
  const balance = useWalletStore((state) => state.balance);
  const known = useWalletStore((state) => state.known);
  const [tab, setTab] = useState<'packs' | 'history'>('packs');
  const [historyPage, setHistoryPage] = useState(1);

  const packsQuery = useQuery({
    queryKey: ['packs', 1],
    queryFn: () => packService.list(1, 20),
  });
  const historyQuery = useQuery({
    queryKey: ['packs', 'history', historyPage],
    queryFn: () => packService.history(historyPage, 10),
    enabled: tab === 'history',
  });

  const packs = packsQuery.data?.data ?? [];

  return (
    <div className="space-y-5">
      <PageHeader
        eyebrow="Магазин"
        title="Паки карточек"
        subtitle="Открывайте паки и усильте коллекцию. Вероятности редкостей указаны для каждого пака."
        actions={<CoinBalance showLabel size="lg" />}
      />

      <Tabs
        items={[
          { value: 'packs', label: 'Паки', count: packs.length },
          { value: 'history', label: 'История' },
        ]}
        value={tab}
        onChange={(value) => setTab(value as 'packs' | 'history')}
        className="w-fit"
      />

      {tab === 'packs' ? (
        packsQuery.isLoading ? (
          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
            {Array.from({ length: 3 }).map((_, index) => (
              <Skeleton key={index} className="h-96" />
            ))}
          </div>
        ) : packsQuery.isError ? (
          <ErrorState error={packsQuery.error} onRetry={() => packsQuery.refetch()} />
        ) : packs.length === 0 ? (
          <EmptyState
            icon={<ShoppingBag className="h-6 w-6" />}
            title="Паков пока нет"
            description="Администратор ещё не добавил паки. Загляните позже."
          />
        ) : (
          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
            {packs.map((pack, index) => (
              <motion.div
                key={pack.id}
                initial={{ opacity: 0, y: 16 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: index * 0.05 }}
                className="h-full"
              >
                <PackCard
                  pack={pack}
                  balance={known ? balance : undefined}
                  onOpen={() => navigate(`/app/shop/opening/${pack.id}`)}
                  className="h-full"
                />
              </motion.div>
            ))}
          </div>
        )
      ) : historyQuery.isLoading ? (
        <div className="space-y-2">
          {Array.from({ length: 5 }).map((_, index) => (
            <Skeleton key={index} className="h-20" />
          ))}
        </div>
      ) : historyQuery.isError ? (
        <ErrorState
          error={historyQuery.error}
          onRetry={() => historyQuery.refetch()}
        />
      ) : (historyQuery.data?.data.length ?? 0) === 0 ? (
        <EmptyState
          icon={<History className="h-6 w-6" />}
          title="История пуста"
          description="Откройте первый пак, и он появится здесь."
          action={
            <Button onClick={() => setTab('packs')} leftIcon={<Archive className="h-4 w-4" />}>
              К пакам
            </Button>
          }
        />
      ) : (
        <>
          <div className="space-y-2">
            {historyQuery.data?.data.map((opening) => (
              <div
                key={opening.id}
                className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-border bg-bg-card px-4 py-3"
              >
                <div className="flex items-center gap-3">
                  <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-gold/10 text-gold">
                    <PackageOpen className="h-5 w-5" />
                  </span>
                  <div>
                    <p className="text-sm font-semibold text-text-primary">
                      {opening.pack_name}
                    </p>
                    <p className="text-[11px] text-text-muted">
                      {formatDateTime(opening.created_at)} · {opening.cards.length} карточек
                    </p>
                  </div>
                </div>
                <div className="flex items-center gap-4 text-xs">
                  <span className="text-red">−{formatNumber(opening.coins_spent)}</span>
                  <span className="text-text-secondary">
                    Баланс: {formatNumber(opening.balance_after)}
                  </span>
                  <Link
                    to={`/app/shop/opening/${opening.pack_id}`}
                    className="font-semibold text-accent-primary hover:underline"
                  >
                    Повторить
                  </Link>
                </div>
              </div>
            ))}
          </div>
          <Pagination
            meta={historyQuery.data?.meta}
            onPageChange={setHistoryPage}
          />
        </>
      )}
    </div>
  );
}
