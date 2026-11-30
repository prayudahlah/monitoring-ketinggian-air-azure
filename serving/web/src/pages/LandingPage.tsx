import { CtaBand } from '../components/landing/CtaBand'
import { Hero } from '../components/landing/Hero'
import { HowItWorks } from '../components/landing/HowItWorks'
import { LandingFooter } from '../components/landing/LandingFooter'
import { LandingHeader } from '../components/landing/LandingHeader'
import { ServicesSection } from '../components/landing/ServicesSection'
import { StationsSection } from '../components/landing/StationsSection'
import { StatsStrip } from '../components/landing/StatsStrip'

export default function LandingPage() {
  return (
    <div className="min-h-screen bg-surface">
      <LandingHeader />
      <main>
        <div className="mx-auto max-w-[1200px] px-4 sm:px-6 lg:px-8">
          <Hero />
          <StatsStrip />
          <ServicesSection />
          <StationsSection />
          <HowItWorks />
          <CtaBand />
        </div>
      </main>
      <LandingFooter />
    </div>
  )
}
