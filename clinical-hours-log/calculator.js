// Finish date estimate. Runs in the page; sends nothing.
(() => {
  const form = document.querySelector('.calc');
  if (!form) return;
  const value = id => { const el = document.getElementById(id); return el ? parseFloat(el.value) || 0 : 0; };
  const minWeeks = +form.dataset.weeks, minMonths = +form.dataset.months;
  const show = () => {
    const left = Math.max(0, value('c-total') - value('c-now')), pace = value('c-week'), out = document.getElementById('c-out');
    if (pace <= 0) { out.textContent = 'Type the hours you log in a typical week.'; return; }
    const today = new Date(), byHours = new Date(today), byTime = new Date(today);
    byHours.setDate(byHours.getDate() + Math.ceil(left / pace) * 7);
    if (minWeeks) byTime.setDate(byTime.getDate() + Math.max(0, minWeeks - value('c-done')) * 7);
    if (minMonths) byTime.setMonth(byTime.getMonth() + Math.max(0, minMonths - value('c-done')));
    const end = byTime > byHours ? byTime : byHours;
    if (end <= today) { out.textContent = 'You have reached these numbers.'; return; }
    if (end.getFullYear() > today.getFullYear() + 50) { out.textContent = 'At this pace it takes more than 50 years.'; return; }
    const when = end.toLocaleDateString('en-US', { month: 'long', year: 'numeric' });
    out.textContent = 'Around ' + when + (byTime > byHours ? ', because of the minimum time' : '') + '.';
  };
  form.addEventListener('input', show);
  show();
})();
