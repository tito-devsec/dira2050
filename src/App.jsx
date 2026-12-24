import { useEffect } from 'react'
import { gsap, ScrollTrigger, useGSAP, startSmoothScroll, scrollToTarget, reducedMotion } from './lib/motion'
import Nav from './components/Nav'
import Hero from './components/Hero'
import Sources from './components/Sources'
import About from './components/About'
import ServicesTrail from './components/ServicesTrail'
import HowItWorks from './components/HowItWorks'
import DiraStats from './components/DiraStats'
import Pillars from './components/Pillars'
import Opportunities from './components/Opportunities'
import ToaSauti from './components/ToaSauti'
import DiraAI from './components/DiraAI'
import Faq from './components/Faq'
import Contact from './components/Contact'
import Footer from './components/Footer'
import ChatWidget from './components/chat/ChatWidget'

export default function App() {
  useEffect(() => startSmoothScroll(), [])

  // In-page links glide (Lenis) and leave room for the fixed nav.
  useEffect(() => {
    const onClick = (e) => {
      const a = e.target.closest('a[href^="#"]')
      if (!a || e.defaultPrevented || e.metaKey || e.ctrlKey) return
      const href = a.getAttribute('href')
      if (href === '#') return
      e.preventDefault()
      scrollToTarget(href === '#top' ? 0 : href)
      history.replaceState(null, '', href)
    }
    document.addEventListener('click', onClick)
    return () => document.removeEventListener('click', onClick)
  }, [])

  // Scroll reveals: masked words rise into place; blocks fade up.
  useGSAP(() => {
    const refresh = () => ScrollTrigger.refresh()
    document.fonts?.ready.then(refresh)
    window.addEventListener('load', refresh, { once: true })
    if (reducedMotion()) return

    gsap.utils.toArray('[data-split="scroll"]').forEach((heading) => {
      gsap.from(heading.querySelectorAll('.w'), {
        yPercent: 118,
        duration: 1.15,
        ease: 'expo.out',
        stagger: 0.045,
        scrollTrigger: { trigger: heading, start: 'top 88%', once: true },
      })
    })
    gsap.utils.toArray('[data-reveal]').forEach((el) => {
      gsap.from(el, {
        y: 36,
        autoAlpha: 0,
        duration: 1.1,
        ease: 'expo.out',
        scrollTrigger: { trigger: el, start: 'top 92%', once: true },
      })
    })
  }, [])

  return (
    <>
      <a className="skip-link" href="#kuhusu">
        Ruka hadi maudhui
      </a>
      <Nav />
      <main>
        <Hero />
        <div className="cover">
          <Sources />
          <About />
          <ServicesTrail />
          <HowItWorks />
          <DiraStats />
          <Pillars />
          <Opportunities />
          <ToaSauti />
          <DiraAI />
          <Faq />
          <Contact />
        </div>
      </main>
      <Footer />
      <ChatWidget />
    </>
  )
}
