import { useReducedMotion } from 'framer-motion';
import { Target } from 'lucide-react';
import { useEffect, useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';

import { GameHistoryPanel } from '@/components/games/GameHistoryPanel';
import { GameShell } from '@/components/games/GameShell';
import { PenaltyBoard } from '@/components/games/penalty/PenaltyBoard';
import { PenaltyDifficultyStars } from '@/components/games/penalty/PenaltyDifficultyStars';
import { PenaltyMatchSidebar } from '@/components/games/penalty/PenaltyMatchSidebar';
import { PenaltyResultView } from '@/components/games/penalty/PenaltyResultView';
import { PenaltySetup } from '@/components/games/penalty/PenaltySetup';
import { AnimatedNumber } from '@/components/ui/AnimatedNumber';
import { Badge } from '@/components/ui/Badge';
import { GAME_META } from '@/constants/games';
import {
  penaltyDifficultyMeta,
  readStoredPenaltyDifficulty,
  storePenaltyDifficulty,
  type PenaltyDifficulty,
} from '@/constants/penaltyDifficulty';
import { useDocumentTitle } from '@/hooks/useDocumentTitle';
import { useMiniGame } from '@/hooks/useMiniGame';
import { playSfx, startAmbience, stopAmbience } from '@/services/soundService';
import type { PenaltyState } from '@/types/api';

export default function PenaltyPage() {
  useDocumentTitle('Penalty Shootout');
  const navigate = useNavigate();
  const reduceMotion = useReducedMotion();
  const meta = GAME_META.penalty;
  const [difficulty, setDifficulty] = useState<PenaltyDifficulty>(
    readStoredPenaltyDifficulty,
  );
  const [keeperGuess, setKeeperGuess] = useState(1);
  const {
    session,
    state,
    result,
    starting,
    startError,
    clearStartError,
    acting,
    start,
    act,
    reset,
  } = useMiniGame('penalty');

  const game = (state as unknown as PenaltyState | null) ?? null;
  const activeDifficulty = penaltyDifficultyMeta(
    game?.difficulty ?? session?.mode ?? difficulty,
  );
  const activeKey = activeDifficulty.key;

  const previewLog = game?.log ?? [];
  const previewShot = previewLog[previewLog.length - 1];
  const playedShotRef = useRef<number | null>(previewShot?.shot ?? null);

  useEffect(() => {
    if (!previewShot || playedShotRef.current === previewShot.shot) {
      return;
    }
    playedShotRef.current = previewShot.shot;
    if (previewShot.goal) {
      playSfx('net');
      const timer = window.setTimeout(() => playSfx('goal'), 110);
      return () => window.clearTimeout(timer);
    }
    playSfx('save');
  }, [previewShot]);

  const isPlaying = Boolean(session) && !result;

  useEffect(() => {
    if (!isPlaying) {
      stopAmbience();
      return;
    }
    startAmbience();
    return () => stopAmbience();
  }, [isPlaying]);

  const handleDifficultyChange = (value: PenaltyDifficulty) => {
    setDifficulty(value);
    storePenaltyDifficulty(value);
    clearStartError();
  };

  const handleStart = () => {
    storePenaltyDifficulty(difficulty);
    start(difficulty);
  };

  const handleReplay = () => {
    storePenaltyDifficulty(activeKey);
    start(activeKey);
  };

  const handleExit = () => {
    reset();
    navigate('/app/games');
  };

  if (!session) {
    return (
      <div className="space-y-5">
        <PenaltySetup
          difficulty={difficulty}
          onDifficultyChange={handleDifficultyChange}
          onStart={handleStart}
          starting={starting}
          error={startError}
        />
        <GameHistoryPanel gameCode="penalty" />
      </div>
    );
  }

  if (result) {
    const finalMeta = penaltyDifficultyMeta(
      (result.result_data.difficulty as string | undefined) ??
        game?.difficulty ??
        session.mode,
    );
    const finalGoals = Number(result.result_data.goals ?? game?.goals ?? 0);
    const finalShots = Number(result.result_data.shots ?? game?.shots ?? 0);
    const finalSaves = Number(
      result.result_data.saves ?? finalShots - finalGoals,
    );
    const finalAccuracy = Number(
      result.result_data.accuracy ??
        (finalShots ? (finalGoals / finalShots) * 100 : 0),
    );
    const finalBestStreak = Number(
      result.result_data.best_streak ?? game?.best_streak ?? 0,
    );
    const finalKeeperGuesses = Number(
      result.result_data.keeper_guesses ?? game?.keeper_guesses ?? 0,
    );
    const finalKeeperCorrect = Number(
      result.result_data.keeper_guesses_correct ??
        game?.keeper_guesses_correct ??
        0,
    );

    return (
      <PenaltyResultView
        result={result}
        difficulty={finalMeta}
        goals={finalGoals}
        saves={finalSaves}
        accuracy={finalAccuracy}
        bestStreak={finalBestStreak}
        keeperGuesses={finalKeeperGuesses}
        keeperGuessesCorrect={finalKeeperCorrect}
        starting={starting}
        onReplay={handleReplay}
        onChangeDifficulty={reset}
        onExit={handleExit}
      />
    );
  }

  const shots = game?.shots ?? 0;
  const goals = game?.goals ?? 0;
  const saves = game?.saves ?? shots - goals;
  const maxShots = game?.max_shots ?? 5;
  const lastShot = game?.log?.[game.log.length - 1];
  const keeperSpeed = game?.keeper_speed ?? activeDifficulty.keeperSpeed;

  return (
    <GameShell
      title={meta.title}
      subtitle="Выберите сектор для удара"
      backTo="/app/games"
      expiresAt={session.expiresAt}
      totalSeconds={session.timeLimitSeconds}
      onExpire={reset}
      headerRight={
        <div className="flex items-center gap-2">
          <span
            className="inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-[10px] font-extrabold uppercase tracking-wide"
            style={{
              borderColor: `${activeDifficulty.color}66`,
              background: activeDifficulty.soft,
              color: activeDifficulty.color,
            }}
          >
            {activeDifficulty.label}
            <PenaltyDifficultyStars
              stars={activeDifficulty.stars}
              color={activeDifficulty.color}
              className="ml-0.5"
            />
          </span>
          <Badge variant="info">
            <Target className="h-3 w-3" />
            <AnimatedNumber value={game?.score ?? 0} duration={600} />
          </Badge>
        </div>
      }
      aside={
        <PenaltyMatchSidebar
          shots={shots}
          maxShots={maxShots}
          goals={goals}
          saves={saves}
          streak={game?.streak ?? 0}
          bestStreak={game?.best_streak ?? 0}
          keeperGuesses={game?.keeper_guesses ?? 0}
          keeperGuessesCorrect={game?.keeper_guesses_correct ?? 0}
          log={game?.log ?? []}
          difficulty={activeDifficulty}
        />
      }
    >
      <PenaltyBoard
        lastShot={lastShot}
        shots={shots}
        maxShots={maxShots}
        acting={acting}
        finished={Boolean(game?.finished)}
        keeperSpeed={keeperSpeed}
        reduceMotion={Boolean(reduceMotion)}
        keeperGuess={keeperGuess}
        onKeeperGuessChange={setKeeperGuess}
        onShoot={(sector) => {
          playSfx('kick');
          void act('shoot', {
            sector,
            keeper_guess: keeperGuess,
          });
        }}
      />
    </GameShell>
  );
}
