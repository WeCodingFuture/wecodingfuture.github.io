/* Small calculators for the Elektrik Limiti guide pages (browser only, nothing is sent or stored).
   Tier rule and prices: EPDK decision 14461, Resmi Gazete 04.04.2026 no. 33214, annex table, "Mesken" low voltage,
   single rate: up to 8 kWh/day average 49.4065 + 242.4900 kr/kWh, above it 189.5808 + 242.4900 kr/kWh, taxes excluded. */
(function (root) {
  "use strict";
  var GUNLUK_SINIR = 8, DUSUK_TL = 2.918965, YUKSEK_TL = 4.320708, YILLIK_LIMIT = 3000;

  function kademe(kwh, gun) {
    if (!(kwh >= 0 && gun > 0)) return null;
    var sinir = GUNLUK_SINIR * gun;
    var dusuk = Math.min(kwh, sinir), yuksek = Math.max(0, kwh - sinir);
    return { sinir: sinir, dusuk: dusuk, yuksek: yuksek, tutar: dusuk * DUSUK_TL + yuksek * YUKSEK_TL };
  }
  // pay: share of the yearly 3,000 kWh used by `gun` days of use, in percent.
  function cihaz(watt, saat, gun) {
    if (!(watt >= 0 && saat >= 0 && saat <= 24 && gun > 0)) return null;
    var kwh = watt * saat * gun / 1000;
    return { kwh: kwh, pay: kwh / YILLIK_LIMIT * 100 };
  }
  var api = { kademe: kademe, cihaz: cihaz };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  if (typeof document === "undefined") return;

  function tr(n, d) { return n.toLocaleString("tr-TR", { minimumFractionDigits: d || 0, maximumFractionDigits: d || 0 }); }
  function val(id) { // "1.200" = 1200, "7,5" = "7.5"
    var t = document.getElementById(id).value.trim();
    if (t.indexOf(",") >= 0) t = t.replace(/\./g, "").replace(",", ".");
    else if (/^\d{1,3}(\.\d{3})+$/.test(t)) t = t.replace(/\./g, "");
    return t === "" ? NaN : Number(t);
  }
  var out = document.getElementById("a-out");
  if (!out) return;
  function update() {
    var r;
    if (document.getElementById("k-kwh")) {
      r = kademe(val("k-kwh"), val("k-gun"));
      out.textContent = !r ? "Tüketimi ve gün sayısını yaz." :
        "Düşük kademe " + tr(r.dusuk) + " kWh, yüksek kademe " + tr(r.yuksek) + " kWh. Vergiler hariç yaklaşık " + tr(r.tutar) + " TL.";
    } else {
      r = cihaz(val("c-watt"), val("c-saat"), val("c-gun"));
      out.textContent = !r ? "Gücü, saati (en çok 24) ve gün sayısını yaz." :
        "Yaklaşık " + tr(r.kwh, r.kwh < 10 ? 1 : 0) + " kWh. Yıllık 3.000 kWh limitinin yüzde " + tr(r.pay, 1) + " kadarı.";
    }
  }
  Array.prototype.forEach.call(document.querySelectorAll(".calc input"), function (i) { i.addEventListener("input", update); });
  update();
})(typeof window !== "undefined" ? window : this);
