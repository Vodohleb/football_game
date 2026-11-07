import { MotionConfig } from 'framer-motion';
import { RouterProvider } from 'react-router-dom';

import { router } from '@/app/router';
import { ErrorBoundary } from '@/components/feedback/ErrorBoundary';
import { OfflineBanner } from '@/components/feedback/OfflineBanner';
import { ToastViewport } from '@/components/ui/ToastViewport';
import { useLowEffects } from '@/hooks/useLowEffects';

export function App() {
  useLowEffects();
  return (
    <MotionConfig reducedMotion="user">
      <ErrorBoundary>
        <OfflineBanner />
        <RouterProvider router={router} />
        <ToastViewport />
      </ErrorBoundary>
    </MotionConfig>
  );
}
