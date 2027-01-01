document.addEventListener("DOMContentLoaded", () => {
  document.querySelectorAll("[data-share-product]").forEach((button) => {
    button.addEventListener("click", async () => {
      const shareData = {
        title: document.title,
        text: "Explore this farm-direct organic product on PureEcoMart",
        url: window.location.href,
      };
      try {
        if (navigator.share) {
          await navigator.share(shareData);
        } else {
          await navigator.clipboard.writeText(window.location.href);
          const original = button.innerHTML;
          button.textContent = "Link copied";
          setTimeout(() => { button.innerHTML = original; }, 1800);
        }
      } catch (_) {
        // The browser canceled sharing or denied clipboard access.
      }
    });
  });

  // Auto-dismiss toast notifications
  document.querySelectorAll("[data-toast]").forEach((el) => {
    setTimeout(() => {
      el.style.transition = "opacity 0.35s ease, transform 0.35s ease";
      el.style.opacity = "0";
      el.style.transform = "translateY(-8px)";
      setTimeout(() => el.remove(), 400);
    }, 4800);
  });

  // Full-width seasonal hero carousel
  const slides = Array.from(document.querySelectorAll("[data-hero-slide]"));
  if (slides.length > 1) {
    let idx = 0;
    let timer = null;
    const show = (nextIdx) => {
      idx = (nextIdx + slides.length) % slides.length;
      slides.forEach((s, i) => {
        s.classList.toggle("opacity-100", i === idx);
        s.classList.toggle("pointer-events-auto", i === idx);
        s.classList.toggle("opacity-0", i !== idx);
        s.classList.toggle("pointer-events-none", i !== idx);
      });
    };
    const start = () => { timer = setInterval(() => show(idx + 1), 6500); };
    const reset = () => { clearInterval(timer); start(); };
    document.querySelectorAll("[data-hero-prev]").forEach((b) =>
      b.addEventListener("click", () => { show(idx - 1); reset(); })
    );
    document.querySelectorAll("[data-hero-next]").forEach((b) =>
      b.addEventListener("click", () => { show(idx + 1); reset(); })
    );
    show(0);
    start();
  }

  // Site-wide category drawer
  const drawer = document.getElementById("amzDrawer");
  const backdrop = document.getElementById("amzDrawerBackdrop");
  const openDrawer = () => {
    if (!drawer || !backdrop) return;
    drawer.classList.remove("-translate-x-full");
    backdrop.classList.remove("hidden");
    document.body.classList.add("overflow-hidden");
  };
  const closeDrawer = () => {
    if (!drawer || !backdrop) return;
    drawer.classList.add("-translate-x-full");
    backdrop.classList.add("hidden");
    document.body.classList.remove("overflow-hidden");
  };
  document.querySelectorAll("[data-drawer-open]").forEach((b) => b.addEventListener("click", openDrawer));
  document.querySelectorAll("[data-drawer-close]").forEach((b) => b.addEventListener("click", closeDrawer));
  if (backdrop) backdrop.addEventListener("click", closeDrawer);

  // Delivery pincode selection modal
  const pinModal = document.getElementById("pincodeModal");
  const pinLabel = document.getElementById("headerPinLabel");
  const savedPin = localStorage.getItem("pem_pincode");
  if (savedPin && pinLabel) pinLabel.textContent = savedPin;
  document.querySelectorAll("[data-pin-open]").forEach((b) =>
    b.addEventListener("click", () => pinModal && pinModal.classList.remove("hidden"))
  );
  document.querySelectorAll("[data-pin-close]").forEach((b) =>
    b.addEventListener("click", () => pinModal && pinModal.classList.add("hidden"))
  );
  const pinSaveForm = document.getElementById("headerPinForm");
  if (pinSaveForm) {
    pinSaveForm.addEventListener("submit", () => {
      const inp = pinSaveForm.querySelector('input[name="pincode"]');
      if (inp && /^[1-9][0-9]{5}$/.test(inp.value.trim())) {
        localStorage.setItem("pem_pincode", inp.value.trim());
        if (pinLabel) pinLabel.textContent = inp.value.trim();
      }
    });
  }

  // Shelf left/right scroll buttons
  document.querySelectorAll("[data-shelf-scroll]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const targetId = btn.getAttribute("data-shelf-target");
      const dir = parseInt(btn.getAttribute("data-shelf-scroll"), 10);
      const rail = document.getElementById(targetId);
      if (rail) rail.scrollBy({ left: dir * 560, behavior: "smooth" });
    });
  });

  // Copy coupon code buttons
  document.querySelectorAll("[data-copy-code]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const code = btn.getAttribute("data-copy-code");
      try {
        await navigator.clipboard.writeText(code);
        const orig = btn.innerText;
        btn.innerText = "Copied ✓";
        setTimeout(() => (btn.innerText = orig), 1800);
      } catch (e) {
        prompt("Copy coupon code:", code);
      }
    });
  });

  // Product thumbnail switcher
  document.querySelectorAll("[data-thumb-src]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const mainImg = document.getElementById("mainProductImage");
      if (mainImg) {
        mainImg.src = btn.getAttribute("data-thumb-src");
        document.querySelectorAll("[data-thumb-src]").forEach((b) =>
          b.classList.remove("ring-2", "ring-amber-500")
        );
        btn.classList.add("ring-2", "ring-amber-500");
      }
    });
  });

  // Quantity stepper buttons
  const qtyInput = document.getElementById("detailQtyInput");
  document.querySelectorAll("[data-qty-step]").forEach((btn) => {
    btn.addEventListener("click", () => {
      if (!qtyInput) return;
      const step = parseInt(btn.getAttribute("data-qty-step"), 10);
      const max = parseInt(qtyInput.getAttribute("max") || "50", 10);
      qtyInput.value = Math.max(1, Math.min(max, (parseInt(qtyInput.value, 10) || 1) + step));
    });
  });
});
