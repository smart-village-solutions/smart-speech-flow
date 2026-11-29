import { screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it, vi } from 'vitest';
import { renderWithProviders } from '@/test/renderWithProviders';
import { AppHeader } from '@/ui/patterns/AppHeader';

function setup(brand: 'ssf' | 'kassel' = 'kassel', theme: 'light' | 'dark' = 'dark') {
  const handlers = { onBack: vi.fn(), onHome: vi.fn(), onFeedback: vi.fn() };
  renderWithProviders(<AppHeader {...handlers} />, { brand, theme });
  return handlers;
}

describe('AppHeader', () => {
  it('exposes back, home, feedback and theme controls', () => {
    setup();

    expect(screen.getByRole('button', { name: /^back$/i })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /home/i })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /^feedback$/i })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /theme/i })).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: /brand/i })).not.toBeInTheDocument();
  });

  it('calls each handler', async () => {
    const handlers = setup();

    await userEvent.click(screen.getByRole('button', { name: /^back$/i }));
    await userEvent.click(screen.getByRole('button', { name: /home/i }));
    await userEvent.click(screen.getByRole('button', { name: /^feedback$/i }));

    expect(handlers.onBack).toHaveBeenCalledOnce();
    expect(handlers.onHome).toHaveBeenCalledOnce();
    expect(handlers.onFeedback).toHaveBeenCalledOnce();
  });

  it('renders the fixed logo in a white 180px header', () => {
    setup();

    const logo = screen.getByRole('img', { name: 'KasselDIALOG' });
    expect(logo).toHaveAttribute('src', '/assets/Logo.png');
    expect(logo).toHaveClass('w-full');

    const header = screen.getByRole('banner');
    expect(header).toHaveAttribute('data-dark-surface', 'false');
    expect(header).toHaveClass('bg-white', 'shadow-[0_2px_6px_rgba(0,0,0,0.08)]');
    // The height is the token, so a compact shell (keyboard open) can shrink it.
    expect(header.firstElementChild).toHaveClass('h-header', 'content-start');
  });

  it('drops the logo block while the shell says the keyboard is open', () => {
    setup();

    const block = screen.getByRole('img', { name: 'KasselDIALOG' }).parentElement;
    expect(block).toHaveClass('h-header-logo', 'group-data-[keyboard=open]/shell:hidden');
  });

  it.each([
    ['light', 'text-black', 'false'],
    ['dark', 'text-fg-strong', 'true'],
  ] as const)('renders the bundled SSF logo on the %s surface', (theme, ink, dark) => {
    setup('ssf', theme);

    const logo = screen.getByRole('img', { name: 'KasselDIALOG' });
    expect(logo).toHaveAttribute('viewBox', '0 0 106.566 46');
    expect(logo).toHaveClass('self-center', ink);
    expect(screen.getByRole('banner')).toHaveAttribute('data-dark-surface', dark);
  });
});
