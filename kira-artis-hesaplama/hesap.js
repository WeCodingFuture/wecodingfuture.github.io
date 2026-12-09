/* Kira artış hesaplayıcı: veri /data/rent-rules-tr.json'dan okunur (uygulamayla aynı tek kaynak).
   Sayfada sabit oran yok. Saf fonksiyonlar `RentCalc` altında (Node'da test edilebilir). */
(function (root) {
  "use strict";
  var MONTHS = ["Ocak","Şubat","Mart","Nisan","Mayıs","Haziran","Temmuz","Ağustos","Eylül","Ekim","Kasım","Aralık"];
  // Optional: App Store Connect provider token (pt). Empty = links carry only ct and mt.
  var PROVIDER_TOKEN = "129851323";

  function monthLabel(ym) { var p = ym.split("-"); return MONTHS[Number(p[1]) - 1] + " " + p[0]; }
  function dateLabel(iso) { var p = iso.split("-"); return Number(p[2]) + " " + MONTHS[Number(p[1]) - 1] + " " + p[0]; }

  // "12.500,50" | "12500" | "12 500 ₺" -> number, or NaN
  function parseTl(s) {
    s = String(s).replace(/[\s₺]|TL/gi, "");
    if (!s) return NaN;
    if (s.indexOf(",") >= 0) s = s.replace(/\./g, "").replace(",", ".");
    else if (/^\d{1,3}(\.\d{3})+$/.test(s)) s = s.replace(/\./g, "");
    return /^\d+(\.\d+)?$/.test(s) ? parseFloat(s) : NaN;
  }
  function fmtTl(n) { return n.toLocaleString("tr-TR", { minimumFractionDigits: 2, maximumFractionDigits: 2 }) + " ₺"; }
  function fmtPct(n) { return "%" + n.toLocaleString("tr-TR", { minimumFractionDigits: 2, maximumFractionDigits: 2 }); }

  // Last month (YYYY-MM) that a residential/other temporary cap still covered, from the JSON rules.
  function capEndMonth(data) {
    var end = "";
    (data.rules || []).forEach(function (r) {
      if (/^min\(/.test(r.formula || "") && r.validThrough && r.validThrough > end) end = r.validThrough;
    });
    return end ? end.slice(0, 7) : "";
  }
  // Months the calculator offers: newest first, at most `count`, only months after any temporary cap ended.
  function offered(data, count) {
    var cap = capEndMonth(data);
    var list = data.rates.filter(function (r) { return !cap || r.month > cap; });
    return list.slice(-count).reverse();
  }
  function calc(rent, ratePct) {
    var newRent = Math.round(rent * (1 + ratePct / 100) * 100) / 100;
    return { newRent: newRent, diff: Math.round((newRent - rent) * 100) / 100 };
  }
  function appStoreUrl(ct) {
    return "https://apps.apple.com/app/id6838456455?" + (PROVIDER_TOKEN ? "pt=" + PROVIDER_TOKEN + "&" : "") + "ct=" + ct + "&mt=8";
  }

  var api = { parseTl: parseTl, calc: calc, offered: offered, capEndMonth: capEndMonth, monthLabel: monthLabel, dateLabel: dateLabel, fmtTl: fmtTl, fmtPct: fmtPct, appStoreUrl: appStoreUrl };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  root.RentCalc = api;
  if (typeof document === "undefined") return;

  var $ = function (id) { return document.getElementById(id); };
  var data = null, rows = [];

  function setLinks() {
    Array.prototype.forEach.call(document.querySelectorAll("a[data-ct]"), function (a) { a.href = appStoreUrl(a.getAttribute("data-ct")); });
  }
  function fail() {
    $("out").hidden = false;
    $("out").innerHTML = '<p class="error">Oranlar şu an yüklenemedi. Sayfayı yenileyin; olmazsa güncel oran Kira Defteri uygulamasında görünür.</p>';
  }
  function render() {
    if (!data) return;
    var sel = $("month").value, rent = parseTl($("rent").value);
    var r = rows.filter(function (x) { return x.month === sel; })[0];
    var out = $("out");
    if (!r) return;
    if (!(rent > 0)) {
      out.hidden = false;
      out.innerHTML = '<p>' + monthLabel(sel) + ' yenilemeleri için yasal üst sınır oranı: <span class="big">' + fmtPct(r.cpi12mAvg) + '</span></p><p class="muted">Yeni kira tutarını görmek için mevcut kirayı yazın.</p>';
      return;
    }
    var c = calc(rent, r.cpi12mAvg);
    out.hidden = false;
    out.innerHTML =
      '<p>' + monthLabel(sel) + ' yenilemesi için yasal üst sınır oranı</p><p class="big">' + fmtPct(r.cpi12mAvg) + '</p>' +
      '<dl class="kv"><dt>Mevcut kira</dt><dd>' + fmtTl(rent) + '</dd><dt>En fazla artış tutarı</dt><dd>' + fmtTl(c.diff) +
      '</dd><dt>Yeni kira (üst sınır)</dt><dd>' + fmtTl(c.newRent) + '</dd></dl>' +
      '<div class="callout"><p>Bu tutar, sözleşme hükümleri ve özel durumlar (ör. beş yıl kuralı, yabancı para) dikkate alınmadan hesaplanan <strong>üst sınırdır</strong>; daha düşük bir artış üzerinde de anlaşılabilir.</p></div>' +
      '<p><a class="btn btn-light" data-ct="web-kira-hesaplama-sonuc" href="#">Sözleşmeyi ve artış mesajını Kira Defteri\'nde sakla</a></p>';
    setLinks();
  }
  function init(d) {
    data = d; rows = d.rates;
    var opts = offered(d, 24);
    $("month").innerHTML = opts.map(function (r) { return '<option value="' + r.month + '">' + monthLabel(r.month) + '</option>'; }).join("");
    $("month").value = opts[0].month;
    $("updated").textContent = dateLabel(d.updatedAt);
    $("latest").textContent = monthLabel(d.rates[d.rates.length - 1].month);
    $("rows").innerHTML = opts.map(function (r) {
      return '<tr><td>' + monthLabel(r.month) + '</td><td>' + fmtPct(r.cpi12mAvg) + '</td><td>' + dateLabel(r.publishedAt) + '</td></tr>';
    }).join("");
    $("current-rate").textContent = fmtPct(opts[0].cpi12mAvg);
    $("current-month").textContent = monthLabel(opts[0].month);
    render();
  }

  setLinks();
  $("calc").addEventListener("submit", function (e) { e.preventDefault(); render(); });
  $("rent").addEventListener("input", render);
  $("month").addEventListener("change", render);
  fetch("/data/rent-rules-tr.json", { cache: "no-cache" }).then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); }).then(init).catch(fail);
})(typeof window !== "undefined" ? window : globalThis);
