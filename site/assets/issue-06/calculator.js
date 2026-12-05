/* Editorial teaching model. No vendor software, network or stored data. */
(function (root) {
  'use strict';
  const SCALE = 1000000n;
  const TEXT = {
    ru: {
      priceA: 'Цена А', priceB: 'Цена Б', minimum: 'Минимум А', demand: 'Потребность',
      invalid: places => 'введите неотрицательное число, не более ' + places + ' знаков после запятой.',
      tooLarge: 'значение слишком велико для этой модели.',
      bothZero: 'Оба платежа равны нулю при любой потребности.',
      noMinimumEqual: 'Минимума нет, цены одинаковы: платежи равны при любом объёме.',
      noMinimum: side => 'Минимума нет: при положительной потребности меньше платёж у ' + side + '.',
      samePrice: 'До минимума А меньше платёж у Б; начиная с минимума платежи равны.',
      bLower: 'При положительной потребности меньше платёж у Б: его цена ниже и минимума нет.',
      aZero: 'А имеет нулевую цену: при положительной потребности его платёж меньше; при нулевой платежи равны.',
      cross: value => 'Расчётное равенство — ' + value + ' т. Ниже этого объёма меньше платёж у Б, выше — у А.',
      tiny: 'менее 0,000001', about: 'около ', rounding: 'Граница рассчитана до округления платежей. ',
      a: 'А', b: 'Б', paymentA: 'Платёж А', paymentB: 'Платёж Б', difference: 'Разница', equal: 'Платежи равны',
      lower: (side, amount) => 'У ' + side + ' меньше на ' + amount
    },
    en: {
      priceA: 'Price A', priceB: 'Price B', minimum: 'Minimum A', demand: 'Requirement',
      invalid: places => 'enter a non-negative number with no more than ' + places + ' decimal places.',
      tooLarge: 'the value is too large for this model.',
      bothZero: 'Both payments are zero at every level of demand.',
      noMinimumEqual: 'There is no minimum and the prices are equal: payments are equal at every volume.',
      noMinimum: side => 'There is no minimum: at positive demand, ' + side + ' has the lower payment.',
      samePrice: 'Below A\'s minimum, B has the lower payment; at or above the minimum, payments are equal.',
      bLower: 'At positive demand, B has the lower payment: its unit price is lower and it has no minimum.',
      aZero: 'A has a zero unit price: at positive demand, its payment is lower; at zero demand, payments are equal.',
      cross: value => 'Payments are equal at ' + value + ' tonnes. Below that volume, B has the lower payment; above it, A does.',
      tiny: 'less than 0.000001', about: 'approximately ', rounding: 'This comparison is before payment rounding. ',
      a: 'A', b: 'B', paymentA: 'Payment A', paymentB: 'Payment B', difference: 'Difference', equal: 'Payments are equal',
      lower: (side, amount) => side + ' is lower by ' + amount
    }
  };
  function fixed(value, places, max, label, language = 'ru') {
    const words = TEXT[language === 'en' ? 'en' : 'ru'];
    const text = String(value).trim().replace(',', '.');
    if (!new RegExp('^\\d+(?:\\.\\d{1,' + places + '})?$').test(text)) {
      throw new Error(label + ': ' + words.invalid(places));
    }
    const parts = text.split('.');
    const units = BigInt(parts[0]) * (10n ** BigInt(places)) + BigInt((parts[1] || '').padEnd(places, '0'));
    if (units > BigInt(max) * (10n ** BigInt(places))) throw new Error(label + ': ' + words.tooLarge);
    return units;
  }
  function quantity(micro, language = 'ru') {
    const fraction = (micro % SCALE).toString().padStart(6, '0').replace(/0+$/, '');
    return (micro / SCALE).toString() + (fraction ? (language === 'en' ? '.' : ',') + fraction : '');
  }
  function money(cents, language = 'ru') {
    const abs = cents < 0n ? -cents : cents;
    if (language === 'en') return (cents < 0n ? '−' : '') + 'RUB ' + new Intl.NumberFormat('en-GB').format(abs / 100n) + '.' + (abs % 100n).toString().padStart(2, '0');
    return (cents < 0n ? '−' : '') + new Intl.NumberFormat('ru-RU').format(abs / 100n) + ',' + (abs % 100n).toString().padStart(2, '0') + ' ₽';
  }
  function calculate(values, language = 'ru') {
    const words = TEXT[language === 'en' ? 'en' : 'ru'];
    const pa = fixed(values.priceA, 2, 1000000000, words.priceA, language);
    const pb = fixed(values.priceB, 2, 1000000000, words.priceB, language);
    const minimum = fixed(values.minimum, 6, 1000000, words.minimum, language);
    const demand = fixed(values.demand, 6, 1000000, words.demand, language);
    const a = (pa * (demand > minimum ? demand : minimum) + SCALE / 2n) / SCALE;
    const b = (pb * demand + SCALE / 2n) / SCALE;
    let threshold;
    if (pa === 0n && pb === 0n) threshold = words.bothZero;
    else if (minimum === 0n) threshold = pa === pb ? words.noMinimumEqual : words.noMinimum(pa < pb ? words.a : words.b);
    else if (pa === pb) threshold = words.samePrice;
    else if (pa > pb) threshold = words.bLower;
    else if (pa === 0n) threshold = words.aZero;
    else {
      const cross = (pa * minimum + pb / 2n) / pb;
      threshold = words.cross(cross === 0n ? words.tiny : words.about + quantity(cross, language));
    }
    return { a, b, difference: a - b, threshold: words.rounding + threshold };
  }
  function mount(form) {
    const output = form.querySelector('[data-calc-output]');
    const language = form.getAttribute('data-calc-language') === 'en' ? 'en' : 'ru';
    const words = TEXT[language];
    function render() {
      try {
        const values = Object.fromEntries(new FormData(form));
        const result = calculate(values, language);
        output.replaceChildren();
        const rows = [[words.paymentA, money(result.a, language)], [words.paymentB, money(result.b, language)], [words.difference, result.difference === 0n ? words.equal : words.lower(result.difference < 0n ? words.a : words.b, money(result.difference < 0n ? -result.difference : result.difference, language))]];
        const list = document.createElement('dl');
        rows.forEach(([label, value]) => { const dt = document.createElement('dt'); dt.textContent = label; const dd = document.createElement('dd'); dd.textContent = value; list.append(dt, dd); });
        const note = document.createElement('p'); note.textContent = result.threshold;
        output.append(list, note);
        output.removeAttribute('data-error');
      } catch (error) {
        output.textContent = error.message;
        output.setAttribute('data-error', 'true');
      }
    }
    form.addEventListener('input', render);
    form.addEventListener('submit', event => { event.preventDefault(); render(); });
    form.addEventListener('reset', () => setTimeout(render, 0));
    render();
  }
  if (typeof module !== 'undefined' && module.exports) module.exports = { calculate, money, quantity };
  if (typeof document !== 'undefined') document.querySelectorAll('[data-editorial-calculator]').forEach(mount);
})(typeof globalThis !== 'undefined' ? globalThis : this);
