import { Menu, X } from 'lucide-react'
import { useState } from 'react'
import { Link } from 'react-router-dom'
import { BrandWordmark, Monogram } from '../BrandMark'

const NAV_ITEMS = [
  { label: 'Beranda', href: '#top' },
  { label: 'Layanan', href: '#layanan' },
  { label: 'Stasiun', href: '#stasiun' },
  { label: 'Cara kerja', href: '#cara-kerja' },
]

export function LandingHeader() {
  const [menuOpen, setMenuOpen] = useState(false)

  function closeMenu() {
    setMenuOpen(false)
  }

  return (
    <header className="sticky top-0 z-50 w-full border-b border-outline-variant/70 bg-surface-container-lowest">
      <div className="mx-auto flex h-[72px] max-w-[1200px] items-center justify-between px-4 sm:px-6 lg:px-8">
        <Link aria-label="Monitoring Ketinggian Air - beranda" className="min-w-0" to="/">
          <BrandWordmark />
        </Link>

        <nav className="hidden items-center gap-6 md:flex" aria-label="Navigasi utama">
          {NAV_ITEMS.map((item, index) => (
            <a
              className={
                index === 0
                  ? 'text-sm font-semibold text-primary'
                  : 'text-sm text-on-surface-variant transition-colors hover:text-primary'
              }
              href={item.href}
              key={item.href}
            >
              {item.label}
            </a>
          ))}
        </nav>

        <div className="flex items-center gap-3">
          <Link className="btn-primary hidden sm:inline-flex" to="/dashboard">
            Buka Dashboard
          </Link>
          <div className="hidden sm:block">
            <Monogram />
          </div>
          <button
            aria-controls="mobile-navigation"
            aria-expanded={menuOpen}
            aria-label={menuOpen ? 'Tutup menu' : 'Buka menu'}
            className="inline-flex h-9 w-9 items-center justify-center rounded-[10px] border border-outline-variant text-on-surface-variant transition-colors hover:bg-surface-container-low hover:text-primary md:hidden"
            onClick={() => setMenuOpen((open) => !open)}
            type="button"
          >
            {menuOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
          </button>
        </div>
      </div>

      {menuOpen ? (
        <div
          className="border-t border-outline-variant/70 bg-surface-container-lowest px-4 py-4 md:hidden"
          id="mobile-navigation"
        >
          <nav className="flex flex-col gap-1" aria-label="Navigasi mobile">
            {NAV_ITEMS.map((item) => (
              <a
                className="rounded-[10px] px-3 py-2.5 text-sm text-on-surface-variant transition-colors hover:bg-surface-container-low hover:text-primary"
                href={item.href}
                key={item.href}
                onClick={closeMenu}
              >
                {item.label}
              </a>
            ))}
            <Link
              className="btn-primary mt-2 w-full"
              onClick={closeMenu}
              to="/dashboard"
            >
              Buka Dashboard
            </Link>
          </nav>
        </div>
      ) : null}
    </header>
  )
}
