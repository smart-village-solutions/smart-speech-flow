import { describe, expect, it, vi } from 'vitest';
import { screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { renderWithProviders } from '@/test/renderWithProviders';
import { AdminHeader } from '@/ui/patterns/AdminHeader';
import { AppHeader } from '@/ui/patterns/AppHeader';
import { StaffContentSettled } from '@/test/ContentSettled';
import { staffContentBody } from '@/test/contentFixtures';
import { staffContentHandler } from '@/test/handlers';
import { server } from '@/test/setup';

const noop = () => undefined;

function renderAdminHeader(onSignOut = noop) {
  renderWithProviders(
    <>
      <AdminHeader onBack={noop} onHome={noop} onFeedback={noop} onSignOut={onSignOut} />
      <StaffContentSettled />
    </>,
    { locale: 'de' }
  );
  return screen.findByTestId('staff-content-settled');
}

describe('AdminHeader', () => {
  it('carries every customer header control plus the user menu', async () => {
    await renderAdminHeader();

    for (const name of ['Zurück', 'Start', 'Feedback', 'Design wechseln', 'Benutzerkonto']) {
      expect(screen.getByRole('button', { name }), name).toBeInTheDocument();
    }
  });

  it('signs out through the menu', async () => {
    const onSignOut = vi.fn();
    await renderAdminHeader(onSignOut);

    await userEvent.click(screen.getByRole('button', { name: 'Benutzerkonto' }));
    await userEvent.click(screen.getByRole('button', { name: 'Abmelden' }));
    expect(onSignOut).toHaveBeenCalledOnce();
  });

  it('prefers the Staff Studio logo over the installation logo', async () => {
    const logo = { url: 'https://dialog.example.test/staff.png', alternativeText: 'Staff logo' };
    server.use(staffContentHandler({ ...staffContentBody, branding: { logo, icon: null } }));
    await renderAdminHeader();

    expect(screen.getByRole('img', { name: logo.alternativeText })).toHaveAttribute('src', logo.url);
  });
});

describe('AppHeader', () => {
  it('renders no user menu for the customer', () => {
    renderWithProviders(<AppHeader onBack={noop} onHome={noop} onFeedback={noop} />, {
      locale: 'de',
    });
    expect(screen.queryByRole('button', { name: 'Benutzerkonto' })).not.toBeInTheDocument();
  });
});
