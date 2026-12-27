// Sözlük kutuları. Betik çalışmasa da dokunma işler (HTML popover); burası kutuyu
// terimin yanına yerleştirir ve fareyle üzerine gelince açar.
"use strict";
document.querySelectorAll("button.terim").forEach((button) => {
  const box = document.getElementById(button.getAttribute("popovertarget"));
  if (!box || !box.showPopover) return;
  let pinned = false; // tıklamayla açıldı: fare gidince kapanmaz
  let timer;
  const isOpen = () => box.matches(":popover-open");

  const place = () => {
    const gap = 8;
    const word = button.getBoundingClientRect();
    const width = document.documentElement.clientWidth;
    const left = Math.max(gap, Math.min(word.left, width - box.offsetWidth - gap));
    const below = word.bottom + gap;
    const above = word.top - gap - box.offsetHeight;
    const fitsBelow = below + box.offsetHeight <= window.innerHeight - gap;
    box.style.left = `${left}px`;
    box.style.top = `${fitsBelow || above < gap ? Math.max(gap, Math.min(below, window.innerHeight - box.offsetHeight - gap)) : above}px`;
  };
  const open = () => { if (!isOpen()) box.showPopover(); place(); };
  const closeSoon = () => { timer = setTimeout(() => { if (!pinned && isOpen()) box.hidePopover(); }, 200); };

  button.addEventListener("click", (event) => {
    event.preventDefault(); // aç/kapa kararını tarayıcı değil bu betik verir
    if (isOpen() && pinned) { box.hidePopover(); return; }
    pinned = true;
    open();
  });
  button.addEventListener("pointerenter", (event) => {
    if (event.pointerType !== "mouse") return;
    clearTimeout(timer);
    // başka bir kutu tıklanarak açılmışsa onu kapatma
    if (isOpen() || !document.querySelector(".terim-kutu:popover-open")) open();
  });
  button.addEventListener("pointerleave", (event) => { if (event.pointerType === "mouse") closeSoon(); });
  box.addEventListener("pointerenter", () => clearTimeout(timer));
  box.addEventListener("pointerleave", (event) => { if (event.pointerType === "mouse") closeSoon(); });
  box.addEventListener("toggle", (event) => { if (event.newState === "closed") pinned = false; });
  window.addEventListener("scroll", () => { if (isOpen()) place(); }, { passive: true });
  window.addEventListener("resize", () => { if (isOpen()) place(); });
});
