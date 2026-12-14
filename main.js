/* Marano Pizzeria & Café
   Progressive enhancement only — the page is complete without this file. */

(function () {
  "use strict";

  /* Opening hours: Mon–Sat 10:00–21:00, Sunday closed. */
  var OPEN_MINUTES = 10 * 60;
  var CLOSE_MINUTES = 21 * 60;

  /**
   * Read the wall-clock time in the restaurant's timezone, so a visitor in
   * another country still sees the correct open/closed state.
   */
  function localNow() {
    try {
      var parts = new Intl.DateTimeFormat("en-US", {
        timeZone: "Europe/Bratislava",
        weekday: "short",
        hour: "2-digit",
        minute: "2-digit",
        hourCycle: "h23"
      }).formatToParts(new Date());

      var get = function (type) {
        for (var i = 0; i < parts.length; i += 1) {
          if (parts[i].type === type) return parts[i].value;
        }
        return null;
      };

      var weekday = get("weekday");
      var hour = parseInt(get("hour"), 10);
      var minute = parseInt(get("minute"), 10);

      var index = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"].indexOf(weekday);
      if (index === -1 || isNaN(hour)) return null;

      return { day: index, minutes: (hour % 24) * 60 + (minute || 0) };
    } catch (error) {
      return null;
    }
  }

  function describeStatus(now) {
    if (!now) return null;

    var minutes = now.minutes;
    var isSunday = now.day === 0;

    if (!isSunday && minutes >= OPEN_MINUTES && minutes < CLOSE_MINUTES) {
      return {
        state: "open",
        label: "Otvorené do 21:00",
        shortLabel: "Otvorené"
      };
    }

    if (!isSunday && minutes < OPEN_MINUTES) {
      return {
        state: "closed",
        label: "Zatvorené · otvárame 10:00",
        shortLabel: "Zatvorené"
      };
    }

    if (now.day === 6 || isSunday) {
      return {
        state: "closed",
        label: "Zatvorené · pondelok 10:00",
        shortLabel: "Zatvorené"
      };
    }

    return {
      state: "closed",
      label: "Zatvorené · zajtra 10:00",
      shortLabel: "Zatvorené"
    };
  }

  function paintStatus() {
    var nodes = document.querySelectorAll("[data-open-status]");
    if (!nodes.length) return;

    var mqMobile = window.matchMedia("(max-width: 47.99rem)");

    var render = function () {
      var status = describeStatus(localNow());
      if (!status) return;

      Array.prototype.forEach.call(nodes, function (node) {
        var useCompact = node.getAttribute("data-compact") === "true" && mqMobile.matches;
        node.textContent = useCompact ? status.shortLabel : status.label;
        node.setAttribute("data-state", status.state);
      });
    };

    render();
    if (mqMobile.addEventListener) {
      mqMobile.addEventListener("change", render);
    }
    window.setInterval(render, 60000);
  }

  function paintHeader() {
    var header = document.querySelector(".site-header");
    if (!header) return;

    var update = function () {
      header.classList.toggle("is-scrolled", window.scrollY > 12);
    };

    update();
    window.addEventListener("scroll", update, { passive: true });
  }

  /* Accessible mobile navigation drawer */
  function initDrawer() {
    var toggle = document.querySelector(".menu-toggle");
    var drawer = document.getElementById("mobile-drawer");
    if (!toggle || !drawer) return;

    var closeButtons = drawer.querySelectorAll("[data-drawer-close]");
    var panel = drawer.querySelector(".drawer__panel");
    var closeBtn = drawer.querySelector(".drawer__close");
    var lastFocused = null;
    var hideTimer = null;

    var openDrawer = function () {
      if (hideTimer) {
        window.clearTimeout(hideTimer);
        hideTimer = null;
      }
      lastFocused = document.activeElement;
      drawer.hidden = false;
      document.body.classList.add("is-drawer-open");
      toggle.setAttribute("aria-expanded", "true");
      window.requestAnimationFrame(function () {
        drawer.classList.add("is-open");
        if (closeBtn) closeBtn.focus();
      });
    };

    var closeDrawer = function (restoreFocus) {
      if (drawer.hidden) return;
      drawer.classList.remove("is-open");
      document.body.classList.remove("is-drawer-open");
      toggle.setAttribute("aria-expanded", "false");
      hideTimer = window.setTimeout(function () {
        drawer.hidden = true;
        hideTimer = null;
      }, 320);
      if (restoreFocus && lastFocused && typeof lastFocused.focus === "function") {
        lastFocused.focus();
      }
    };

    toggle.addEventListener("click", function () {
      if (drawer.classList.contains("is-open")) {
        closeDrawer(true);
      } else {
        openDrawer();
      }
    });

    Array.prototype.forEach.call(closeButtons, function (el) {
      el.addEventListener("click", function () {
        var isAnchor = el.tagName === "A";
        closeDrawer(!isAnchor);
      });
    });

    document.addEventListener("keydown", function (event) {
      if (event.key === "Escape" && drawer.classList.contains("is-open")) {
        closeDrawer(true);
      }
    });

    var mqDesktop = window.matchMedia("(min-width: 64rem)");
    if (mqDesktop.addEventListener) {
      mqDesktop.addEventListener("change", function (event) {
        if (event.matches) closeDrawer(false);
      });
    }

    if (panel) {
      panel.addEventListener("keydown", function (event) {
        if (event.key !== "Tab") return;
        var focusables = panel.querySelectorAll("a[href], button:not([disabled])");
        if (!focusables.length) return;
        var first = focusables[0];
        var last = focusables[focusables.length - 1];
        if (event.shiftKey && document.activeElement === first) {
          event.preventDefault();
          last.focus();
        } else if (!event.shiftKey && document.activeElement === last) {
          event.preventDefault();
          first.focus();
        }
      });
    }
  }

  function revealOnScroll() {
    var targets = document.querySelectorAll("[data-reveal]");
    if (!targets.length) return;

    var reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (reducedMotion || !("IntersectionObserver" in window)) return;

    document.documentElement.classList.add("js-reveal");

    var observer = new IntersectionObserver(
      function (entries) {
        entries.forEach(function (entry) {
          if (!entry.isIntersecting) return;
          entry.target.classList.add("is-visible");
          observer.unobserve(entry.target);
        });
      },
      { rootMargin: "0px 0px -6% 0px", threshold: 0.05 }
    );

    Array.prototype.forEach.call(targets, function (el) {
      var rect = el.getBoundingClientRect();
      if (rect.top < window.innerHeight * 0.95) {
        el.classList.add("is-visible");
      } else {
        observer.observe(el);
      }
    });
  }

  function paintYear() {
    var node = document.getElementById("year");
    if (!node) return;
    node.textContent = String(new Date().getFullYear());
  }

  /* Highlight the menu section currently in view and keep active pill centered on mobile. */
  function trackMenuSection() {
    var nav = document.querySelector(".menu__nav");
    var links = document.querySelectorAll(".menu__nav a");
    var sections = document.querySelectorAll(".menu__section");
    if (!nav || !links.length || !sections.length) return;

    var linkMap = {};
    Array.prototype.forEach.call(links, function (link) {
      var id = link.getAttribute("href").slice(1);
      linkMap[id] = link;
    });

    var currentId = null;

    var setActive = function (id) {
      if (id === currentId) return;
      currentId = id;
      Array.prototype.forEach.call(links, function (link) {
        var active = link.getAttribute("href") === "#" + id;
        link.classList.toggle("is-active", active);
        if (active) {
          link.setAttribute("aria-current", "true");
        } else {
          link.removeAttribute("aria-current");
        }
      });

      var activeLink = linkMap[id];
      if (activeLink && nav.scrollWidth > nav.clientWidth) {
        var targetLeft =
          activeLink.offsetLeft - (nav.clientWidth - activeLink.offsetWidth) / 2;
        nav.scrollTo({
          left: Math.max(0, targetLeft),
          behavior: "smooth"
        });
      }
    };

    var ticking = false;
    var computeActive = function () {
      ticking = false;
      var offset = 210;
      var winner = null;

      Array.prototype.forEach.call(sections, function (section) {
        if (section.hidden) return;
        var rect = section.getBoundingClientRect();
        if (rect.top <= offset) {
          winner = section.id;
        }
      });

      if (!winner) {
        for (var i = 0; i < sections.length; i += 1) {
          if (!sections[i].hidden) {
            winner = sections[i].id;
            break;
          }
        }
      }

      if (winner) setActive(winner);
    };

    var onScroll = function () {
      if (!ticking) {
        ticking = true;
        window.requestAnimationFrame(computeActive);
      }
    };

    computeActive();
    window.addEventListener("scroll", onScroll, { passive: true });
    window.addEventListener("resize", onScroll, { passive: true });
  }

  /* Instant diacritic-insensitive search across all menu items. */
  function initMenuSearch() {
    var input = document.getElementById("menu-search");
    var clearBtn = document.getElementById("menu-search-clear");
    var meta = document.getElementById("menu-search-meta");
    var empty = document.getElementById("menu-empty");
    var sections = document.querySelectorAll(".menu__section");
    var navLinks = document.querySelectorAll(".menu__nav a");
    if (!input || !sections.length) return;

    var normalize = function (value) {
      return value
        .toLowerCase()
        .normalize("NFD")
        .replace(/[\u0300-\u036f]/g, "")
        .trim();
    };

    var index = Array.prototype.map.call(sections, function (section) {
      var titleEl = section.querySelector(".menu__section-title");
      var subEl = section.querySelector(".menu__section-sub");
      var sectionText = normalize(
        (titleEl ? titleEl.textContent : "") + " " + (subEl ? subEl.textContent : "")
      );
      var items = Array.prototype.map.call(
        section.querySelectorAll(".menu__item"),
        function (item) {
          return {
            el: item,
            text: normalize(item.textContent)
          };
        }
      );
      var countEl = section.querySelector(".menu__section-count");
      return {
        el: section,
        id: section.id,
        text: sectionText,
        items: items,
        countEl: countEl,
        total: items.length
      };
    });

    var applyFilter = function () {
      var raw = input.value;
      var query = normalize(raw);
      if (clearBtn) clearBtn.hidden = !raw.length;

      var matchedTotal = 0;
      var visibleSections = {};

      index.forEach(function (sec) {
        var sectionMatch = query && sec.text.indexOf(query) !== -1;
        var visibleCount = 0;

        sec.items.forEach(function (item) {
          var show = !query || sectionMatch || item.text.indexOf(query) !== -1;
          item.el.hidden = !show;
          if (show) visibleCount += 1;
        });

        sec.el.hidden = visibleCount === 0;
        if (visibleCount > 0) visibleSections[sec.id] = true;
        if (sec.countEl) {
          sec.countEl.textContent = query ? visibleCount + " / " + sec.total : String(sec.total);
        }
        matchedTotal += visibleCount;
      });

      Array.prototype.forEach.call(navLinks, function (link) {
        var id = link.getAttribute("href").slice(1);
        link.hidden = Boolean(query && !visibleSections[id]);
      });

      if (empty) empty.hidden = matchedTotal > 0;
      if (meta) {
        if (!query) {
          meta.textContent = "";
        } else if (matchedTotal === 0) {
          meta.textContent = "0 výsledkov";
        } else if (matchedTotal === 1) {
          meta.textContent = "1 položka";
        } else if (matchedTotal < 5) {
          meta.textContent = matchedTotal + " položky";
        } else {
          meta.textContent = matchedTotal + " položiek";
        }
      }
    };

    input.addEventListener("input", applyFilter);

    if (clearBtn) {
      clearBtn.addEventListener("click", function () {
        input.value = "";
        applyFilter();
        input.focus();
      });
    }
  }

  function init() {
    paintStatus();
    paintHeader();
    initDrawer();
    revealOnScroll();
    paintYear();
    trackMenuSection();
    initMenuSearch();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
