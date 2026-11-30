/** Modo Essencial × Especialista (Spec 0003, H1). Preferência por usuário, em localStorage. */
import React, { createContext, useCallback, useContext, useMemo, useState } from 'react';
import type { UiMode } from '../../content/labels';

const STORAGE_KEY = 'fiscow.ui_mode.v1';

interface ModeContextValue {
  mode: UiMode;
  /** true enquanto o usuário ainda não escolheu (primeiro uso). */
  needsChoice: boolean;
  setMode: (mode: UiMode) => void;
  isEssencial: boolean;
}

const ModeContext = createContext<ModeContextValue | null>(null);

function readStoredMode(): UiMode | null {
  try {
    const saved = window.localStorage.getItem(STORAGE_KEY);
    return saved === 'essencial' || saved === 'especialista' ? saved : null;
  } catch {
    return null;
  }
}

export const ModeProvider: React.FC<{ children: React.ReactNode; initialMode?: UiMode }> = ({
  children,
  initialMode,
}) => {
  const stored = initialMode ?? readStoredMode();
  const [mode, setModeState] = useState<UiMode>(stored ?? 'essencial');
  const [needsChoice, setNeedsChoice] = useState(stored === null);

  const setMode = useCallback((next: UiMode) => {
    setModeState(next);
    setNeedsChoice(false);
    try {
      window.localStorage.setItem(STORAGE_KEY, next);
    } catch {
      // Sem armazenamento (ex.: modo privado): a escolha vale só nesta sessão.
    }
  }, []);

  const value = useMemo(
    () => ({ mode, needsChoice, setMode, isEssencial: mode === 'essencial' }),
    [mode, needsChoice, setMode],
  );
  return <ModeContext.Provider value={value}>{children}</ModeContext.Provider>;
};

export function useMode(): ModeContextValue {
  const ctx = useContext(ModeContext);
  if (!ctx) throw new Error('useMode deve ser usado dentro de <ModeProvider>.');
  return ctx;
}
