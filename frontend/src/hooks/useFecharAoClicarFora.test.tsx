/** Caixas suspensas fecham ao clicar fora, inclusive numa área que intercepta o clique (canvas). */
import React, { useRef, useState } from 'react';
import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { afterEach, describe, expect, it } from 'vitest';
import { useFecharAoClicarFora } from './useFecharAoClicarFora';

const Caixa: React.FC = () => {
  const [aberto, setAberto] = useState(true);
  const ref = useRef<HTMLDivElement | null>(null);
  useFecharAoClicarFora(aberto, ref, () => setAberto(false));
  return (
    <div>
      <div ref={ref}>
        <button type="button" onClick={() => setAberto((v) => !v)}>Menu</button>
        {aberto && <div role="menu">opções</div>}
      </div>
      {/* Como o canvas do React Flow: intercepta o clique e não o deixa seguir */}
      <div
        data-testid="canvas"
        onPointerDown={(e) => e.stopPropagation()}
        onMouseDown={(e) => e.stopPropagation()}
      />
    </div>
  );
};

afterEach(cleanup);

describe('useFecharAoClicarFora', () => {
  it('fecha ao clicar no canvas, mesmo que ele intercepte o clique', () => {
    render(<Caixa />);
    expect(screen.getByRole('menu')).toBeTruthy();
    fireEvent.pointerDown(screen.getByTestId('canvas'));
    expect(screen.queryByRole('menu')).toBeNull();
  });

  it('clicar dentro da caixa não fecha', () => {
    render(<Caixa />);
    fireEvent.pointerDown(screen.getByRole('menu'));
    expect(screen.getByRole('menu')).toBeTruthy();
  });

  it('Esc fecha', () => {
    render(<Caixa />);
    fireEvent.keyDown(document, { key: 'Escape' });
    expect(screen.queryByRole('menu')).toBeNull();
  });
});
