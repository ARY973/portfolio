"use client";

import { useEffect } from "react";

/* The site's scroll reveals are CSS scroll-driven animations
   (animation-timeline: view()). Safari only gained support in version 26,
   so every iPhone on iOS 18 or earlier renders the page completely static.
   It degrades safely — the @supports guard means nothing is hidden — but
   the motion that the design depends on is simply absent.

   This supplies the same arrival with an IntersectionObserver, and only
   where the native version is unavailable.

   It does the arrival, not the departure. The native animation also fades
   elements out as they leave upward, which needs the scroll position on
   every frame; a per-frame scroll handler over a few hundred elements is
   precisely what stutters on the older phones this exists for. Arriving is
   the half that carries the effect. */

const TEXT =
  "main > section:not(:first-of-type) > h2," +
  "main > section:not(:first-of-type) > p," +
  "main > section > div > h2," +
  "main > section > div > p," +
  "main .spine," +
  "main table tbody tr," +
  "main ol > li";

const FIGURE = "main figure, main canvas, main svg";

export default function ScrollReveal() {
  useEffect(() => {
    /* The browser already does this natively — leave it alone. */
    if (
      typeof CSS !== "undefined" &&
      CSS.supports &&
      CSS.supports("animation-timeline: view()")
    ) {
      return;
    }

    /* Someone who asked for less motion gets the static page, not a
       hidden one. */
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;

    const hero = document.querySelector("main > section:first-of-type");
    const targets: Element[] = [];

    for (const [sel, kind] of [
      [TEXT, "text"],
      [FIGURE, "figure"],
    ] as const) {
      document.querySelectorAll(sel).forEach((el) => {
        /* The hero is on screen at load; nothing there should arrive. */
        if (hero && hero.contains(el)) return;
        if (el.hasAttribute("data-reveal")) return;
        el.setAttribute("data-reveal", kind);
        targets.push(el);
      });
    }

    if (!targets.length) return;

    /* Only now does the CSS start hiding anything. If this script never
       runs, the page stays exactly as it is today rather than going blank. */
    document.documentElement.classList.add("js-reveal");

    const io = new IntersectionObserver(
      (entries) => {
        for (const entry of entries) {
          if (!entry.isIntersecting) continue;
          entry.target.classList.add("is-revealed");
          io.unobserve(entry.target);
        }
      },
      { rootMargin: "0px 0px -8% 0px", threshold: 0.01 }
    );

    targets.forEach((el) => io.observe(el));

    /* A safety net: if anything is still hidden after a few seconds —
       an observer that never fired, a layout that never intersected —
       show it. An invisible paragraph is a far worse failure than an
       unanimated one. */
    const failsafe = window.setTimeout(() => {
      document
        .querySelectorAll("[data-reveal]:not(.is-revealed)")
        .forEach((el) => {
          const r = el.getBoundingClientRect();
          if (r.top < window.innerHeight) el.classList.add("is-revealed");
        });
    }, 3000);

    return () => {
      io.disconnect();
      window.clearTimeout(failsafe);
    };
  }, []);

  return null;
}
