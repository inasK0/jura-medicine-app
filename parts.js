const ICONS = {
  check: '<path d="M5 12.5 10 17.5 19.5 7"/>',
  back: '<path d="M4 12h16M14 6l6 6-6 6"/>',
  phone: '<path d="M6 4h3l1.5 4.2-2 1.4a11 11 0 0 0 5.4 5.4l1.4-2 4.200 1.500v3A2.500 2.500 0 0 1 17 20 13 13 0 0 1 4 7a2.500 2.500 0 0 1 2-3z"/>',
  bag: '<path d="M5 8h14l-1 12H6zM9 8a3 3 0 0 1 6 0"/>',
  plus: '<path d="M12 5v14M5 12h14"/>',
}
customElements.define('x-icon', class extends HTMLElement {
  connectedCallback() { this.innerHTML = `<svg class="icon" viewBox="0 0 24 24" aria-hidden="true">${ICONS[this.getAttribute('name')]}</svg>` }
})

// Same grid as week() in art/pillbox.py: 67 points between compartments.
const DAYS = ['السبت', 'الأحد', 'الاثنين', 'الثلاثاء', 'الأربعاء', 'الخميس', 'الجمعة']
const column = (c) => 390 - (258.5 - c * 67)
for (const el of document.querySelectorAll('[data-week]')) {
  el.innerHTML = ['الصباح', 'الظهر', 'المساء', 'النوم'].map((t, c) => `<span class="colname" style="right:${column(c)}px;top:190px">${t}</span>`).join('') +
    DAYS.map((day, r) => {
      const y = 259 + r * 67
      const marks = [0, 1, 2, 3].map((c) => {
        if (r === 1 && c === 1) return `<span class="mark ring" style="right:${column(c)}px;top:${y}px"></span>`
        return r < 3 ? `<span class="mark" style="right:${column(c)}px;top:${y}px"><x-icon name="check"></x-icon></span>` : ''
      }).join('')
      return `<span class="dayname${r === 3 ? ' now' : ''}" style="top:${y}px">${day}</span>${marks}`
    }).join('')
}

// Boards show the real screens, not pictures of them.
for (const slot of document.querySelectorAll('[data-screen]')) {
  const copy = document.getElementById(slot.dataset.screen).cloneNode(true)
  copy.removeAttribute('id'); copy.removeAttribute('data-frame')
  slot.append(copy)
}
