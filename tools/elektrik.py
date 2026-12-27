#!/usr/bin/env python3
"""Build the Elektrik Limiti guide pages (Turkish) and refresh sitemap.xml.

Limits come from the app's own table (apps/elektriklimiti/Shared/Resources/limits-tr.json), so site and app can't disagree.
The product pages (elektrik-limiti/index.html, en/index.html) are hand-edited. Usage: python3 tools/elektrik.py
"""
import sitemap
import json
import pathlib
from html import escape as e

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "elektrik-limiti"
BASE = "https://wecodefuture.net"
APP_ID = "6839972006"
TABLE = json.loads((ROOT.parent / "apps" / "elektriklimiti" / "Shared" / "Resources" / "limits-tr.json").read_text(encoding="utf-8"))
LIMIT = {x["year"]: x["kWh"] for x in TABLE["limits"]}
assert LIMIT == {2026: 4000, 2027: 3000}, "the guide texts are written for these limits; review them"
CHECKED = "26 Aralık 2026"
CHECKED_PRICES = "17 Aralık 2026"  # pages that also cite the tariff table
UPDATED = "2026-12-26"  # last edit of the guide texts (JSON-LD dateModified)

SSS = ('EPDK, SKTT soru ve cevapları', "https://www.epdk.gov.tr/Detay/Icerik/16-38/son-kaynak-tedarik-tarifesi-sktt-sikca-sorulan-sorular")
K2027 = ("EPDK Kurul Kararı 15005 (2027 limiti), Resmî Gazete 31.10.2026, sayı 33416", "https://www.resmigazete.gov.tr/eskiler/2026/10/20261031-9.pdf")
K2026 = ("EPDK Kurul Kararı 13912 (2026 limiti), Resmî Gazete 31.10.2025, sayı 33063", "https://www.resmigazete.gov.tr/eskiler/2025/10/20251031-8.pdf")
TEBLIG = ("Son Kaynak Tedarik Tarifesinin Düzenlenmesi Hakkında Tebliğ, Resmî Gazete 20.01.2018, sayı 30307", "https://www.resmigazete.gov.tr/eskiler/2018/01/20180120-26.htm")
TARIFE = ("EPDK Kurul Kararı 14461 ve eki tarife tablosu, Resmî Gazete 04.04.2026, sayı 33214", "https://www.resmigazete.gov.tr/eskiler/2026/04/20260404-4.pdf")

# Excluding taxes, TL/kWh, low voltage single-rate residential (decision 14461 annex).
LOW, HIGH = (49.4065 + 242.49) / 100, (189.5808 + 242.49) / 100


def tr(n, d=0):
    return f"{n:,.{d}f}".replace(",", "_").replace(".", ",").replace("_", ".")


def cost(monthly, days=30):
    """Cost of one bill without taxes."""
    low = min(monthly, 8 * days)
    return low * LOW + (monthly - low) * HIGH


def table(head, rows):
    h = "".join(f'<th scope="col">{x}</th>' for x in head)
    b = "".join(f'<tr><th scope="row">{r[0]}</th>' + "".join(f"<td>{c}</td>" for c in r[1:]) + "</tr>" for r in rows)
    return f"<table><thead><tr>{h}</tr></thead><tbody>{b}</tbody></table>"


def sec(html):
    return f'<section class="doc-section">{html}</section>'


CALC = '<div class="doc-actions"><a class="btn btn-primary" href="/elektrik-limiti/">Kendi tüketiminle hesapla</a></div>'
TIER_FORM = '''<form class="calc" onsubmit="return false">
<label>Faturadaki tüketim (kWh)<input id="k-kwh" type="text" value="300" inputmode="decimal"></label>
<label>Faturadaki gün sayısı<input id="k-gun" type="text" value="30" inputmode="numeric"></label>
<output id="a-out" aria-live="polite"></output></form>
<p class="muted small">Tek zamanlı mesken tarifesi, 4 Nisan 2026 tablosu, vergiler hariç. Yüksek tarifedeki (SKTT) aboneler için geçerli değil. Yazdıkların bu sayfadan çıkmaz.</p>'''
DEVICE_FORM = '''<form class="calc" onsubmit="return false">
<label>Cihazın gücü (watt)<input id="c-watt" type="text" value="1000" inputmode="decimal"></label>
<label>Günde kaç saat<input id="c-saat" type="text" value="8" inputmode="decimal"></label>
<label>Kaç gün<input id="c-gun" type="text" value="30" inputmode="numeric"></label>
<output id="a-out" aria-live="polite"></output></form>
<p class="muted small">Cihazın bu süre boyunca tam güçte çalıştığı varsayılır. Yazdıkların bu sayfadan çıkmaz.</p>'''

PAGES = [
    dict(slug="2026-tuketimi-2027-limiti", name="2026 tüketimin 2027'yi etkiler mi?",
         title="2026'da 3.000 kWh'yi aştım: 2027'de ne zaman yüksek tarife?",
         desc="2027'nin 3.000 kWh elektrik limitinde 2026 tüketimine de bakılıyor. Ekim, Kasım ya da Aralık 2026'da aştıysan yüksek tarifenin başlayacağı tarih.",
         body=lambda: sec(f'''<h1>2026'da 3.000 kWh'yi aştım, 2027'de ne olur?</h1>
<p><strong>Evet, 2026 tüketimin 2027 için de sayılıyor.</strong> 2026'nın limiti 4.000 kWh olsa bile, 2026'da 3.000 kWh'ye ulaştıysan 2027'de yüksek tarifeye geçersin. EPDK'ya göre limite 2027'de ya da bir önceki yıl olan 2026'da ulaşmak yeterli.</p>
{table(["3.000 kWh'ye ulaştığın fatura", "Yüksek tarife başlar", "Dayanak"], [
 ("Ekim 2026", "1 Ocak 2027", "EPDK örneği"), ("Kasım 2026", "1 Şubat 2027", "Kuralın hesabı"), ("Aralık 2026", "1 Mart 2027", "EPDK örneği"),
 ("Eylül 2026 veya öncesi", "1 Ocak 2027 (tahminimiz)", "EPDK örneği yok")])}
<p>Kural şöyle: yüksek tarife, limite ulaştığın ayı izleyen <strong>üçüncü ayın ilk günü</strong> başlar. Eylül veya öncesinde ulaştıysan bu hesap 2026 içinde bir güne denk gelir. Ama 3.000 kWh limiti 1 Ocak 2027'de yürürlüğe giriyor; bu yüzden tabloda en erken tarih olarak onu yazdık. Kesin tarihi dağıtım şirketine sor.</p>{CALC}''')
         + sec('''<h2 class="first">Önce bunu kontrol et</h2><ol><li>2026 faturalarındaki tüketimleri (kWh) Ocak'tan başlayarak topla.</li><li>Toplamın 3.000'i geçtiği ilk faturanın ayını bul.</li><li>Tablodan başlangıç tarihine bak. Daha önce yüksek tarifeye geçtiysen beklemeden uygulanır.</li></ol>
<p>2026 toplamın 3.000 kWh'nin altındaysa 2027'de saymaya sıfırdan başlarsın.</p>'''),
         faq=[("2026'da 3.500 kWh tükettim. 4.000 limitinin altındayım, yine de etkilenir miyim?", "Evet. 4.000 kWh 2026'nın limiti. 2027'nin limiti 3.000 kWh ve bu limite 2026 tüketimiyle de ulaşılabiliyor."),
              ("2026'da 3.000 kWh'nin altında kaldım. 2027'de ne zaman geçerim?", "2027 içinde 3.000 kWh'ye ulaşırsan, ulaştığın ayı izleyen üçüncü ayın başında. EPDK'nın örneği: Haziran 2027 faturasıyla aşan için 1 Eylül 2027."),
              ("Haber verirler mi?", "Tebliğe göre limite ulaşan tüketiciye kısa mesaj veya e-posta gibi yollarla 15 gün içinde bilgi verilir. İletişim bilgilerinin güncel olduğundan emin ol.")],
         src=[SSS, K2027, K2026, TEBLIG]),
    dict(slug="son-kaynak-tedarik-tarifesi", name="Son kaynak tedarik tarifesi (SKTT) nedir?",
         title="SKTT nedir? Son kaynak tedarik tarifesi ve 2027 limiti",
         desc="Son kaynak tedarik tarifesi (SKTT) kimlere uygulanır, 2027 limiti kaç kWh, birim fiyatı nasıl hesaplanır ve kimler kapsam dışında? Sade anlatım.",
         body=lambda: sec(f'''<h1>Son kaynak tedarik tarifesi (SKTT) nedir?</h1>
<p><strong>SKTT, yıllık tüketimi limite ulaşan ve bir tedarikçiyle ayrıca anlaşması olmayan abonelere uygulanan tarifedir.</strong> 2027'de evler için limit 3.000 kWh. Limite ulaşınca elektriğin enerji bedeli, devlet destekli ulusal tarife yerine piyasadaki maliyete göre hesaplanır. Günlük dilde "yüksek tarife" deniyor.</p>
{table(["Yıl", "Evler için limit"], [("2025", "5.000 kWh"), ("2026", "4.000 kWh"), ("2027", "3.000 kWh")])}
<p>Evler için limit, apartman ve sitelerin ayrı sayaçla ölçülen ortak kullanım yerlerini de kapsar: asansör, hidrofor, merdiven aydınlatması ve kapıcı dairesi gibi. Kamu ve özel hizmetler, sanayi ve aydınlatma gruplarında limit 15.000 kWh; 2027'de değişmedi.</p>{CALC}''')
         + sec('''<h2 class="first">SKTT nasıl hesaplanır?</h2><p class="mono">Enerji bedeli = (PTF + YEKDEM) × 1,05</p>
<ul><li><strong>PTF:</strong> fatura dönemindeki piyasa takas fiyatının ortalaması.</li><li><strong>YEKDEM:</strong> yenilenebilir enerji destek maliyetinin birim payı.</li><li><strong>1,05:</strong> evler için belirlenen katsayı. Diğer gruplarda 1,0938.</li></ul>
<p>Dağıtım bedeli ve vergi oranları değişmez. Piyasa fiyatı her ay değiştiği için SKTT'nin sabit bir birim fiyatı yoktur.</p>''')
         + sec('''<h2 class="first">Kimler kapsam dışında?</h2><p>EPDK'nın mesken grubunda düzenlemenin dışında tuttuğu aboneler:</p><ul><li>Camiler, ibadethaneler, cemevleri ve dernekler</li><li>Şehit aileleri, muharip ve malul gaziler</li><li>Diyaliz destek ünitesi, solunum cihazı gibi yaşam destek cihazına bağımlı olanlar</li><li>Köy içme suları ve AFAD'ın geçici barınma merkezleri</li></ul><p>Bu gruplardan birindeysen aboneliğinin doğru kayıtlı olduğunu dağıtım ya da tedarik şirketine sor.</p>'''),
         faq=[("SKTT'ye kendim mi başvurmalıyım?", "Hayır. Limite ulaşan ve ikili anlaşması olmayan aboneyi görevli tedarik şirketi kendiliğinden bu tarifeye alır."),
              ("İkili anlaşma yapmak zorunda mıyım?", "Hayır. EPDK'ya göre ikili anlaşma zorunlu değil. Yapmazsan elektriğin kesilmez, SKTT üzerinden faturalanırsın."),
              ("Limit tam 3.000 kWh ise dahil miyim?", "Evet. Limite eşit veya üzerinde tüketimi olanlar yüksek tüketimli sayılıyor.")],
         src=[SSS, K2027, K2026, TEBLIG]),
    dict(slug="elektrik-devlet-destegi", name="Elektrikte devlet desteği kaç kWh'de biter?",
         title="Elektrikte devlet desteği 2027: yıllık kaç kWh'de kalkıyor?",
         desc="Evlerde elektrik desteği 2027'de yıllık 3.000 kWh'de bitiyor. Ayda ve günde kaç kWh ettiği, kimlerin etkilendiği ve desteğin geri gelme şartı.",
         body=lambda: sec(f'''<h1>Elektrikte devlet desteği kaç kWh'de biter?</h1>
<p><strong>2027'de yıllık 3.000 kWh'de.</strong> Devlet desteği, ulusal tarifedeki enerji bedeline uygulanıyor. Yıllık tüketimi limite ulaşan evler bu tarifeden çıkıp <a href="/elektrik-limiti/son-kaynak-tedarik-tarifesi/">maliyete göre hesaplanan tarifeye</a> geçiyor.</p>
{table(["Süre", "3.000 kWh'ye denk gelen"], [("Yılda", "3.000 kWh"), ("Ayda ortalama", "250 kWh"), ("Günde ortalama", f"{tr(3000 / 365, 1)} kWh")])}
<p>Destek aylık değil, yıllık toplam tüketime göre kalkar. Bir ay 400 kWh kullanman tek başına seni limitin üstüne çıkarmaz. Önemli olan 1 Ocak'tan itibaren biriken toplam.</p>{CALC}''')
         + sec('''<h2 class="first">Destek kalkınca faturada ne değişir?</h2>
<ul><li><strong>Enerji bedeli değişir.</strong> Destekli fiyat yerine piyasa maliyetine göre her fatura dönemi için hesaplanır.</li><li><strong>Dağıtım bedeli değişmez.</strong> Aynı abone grubundaki herkes için aynıdır.</li><li><strong>Vergi oranları değişmez.</strong> Enerji bedeli yükselirse ödediğin vergi de artar.</li></ul>
<p>Şehit aileleri, muharip ve malul gaziler ile yaşam destek cihazına bağımlı olanlar gibi bazı aboneler düzenlemenin dışında. <a href="/elektrik-limiti/son-kaynak-tedarik-tarifesi/">Tam liste SKTT sayfasında</a>.</p>
<h2>Kaç kişi etkileniyor?</h2><p>EPDK'nın verdiği sayılara göre 44,2 milyon mesken abonesinin yaklaşık 6,5 milyonu, yani yüzde 14,7'si 2027'de yüksek tüketimli grupta olacak.</p>'''),
         faq=[("Devlet desteği tamamen kalkıyor mu?", "Hayır. Yıllık tüketimi 3.000 kWh'nin altında kalan evlere ulusal tarife uygulanmaya devam ediyor."),
              ("Desteği kaybedersem geri gelir mi?", "Evet. Bir takvim yılındaki tüketimin, sonraki yıl için belirlenen limitin altında kalırsa ulusal tarifeye dönersin."),
              ("2026 tüketimim önemli mi?", "Evet. 2026'da 3.000 kWh'ye ulaşanlar da 2027'de yüksek tarifeye geçiyor.")],
         src=[SSS, K2027]),
    dict(slug="yillik-elektrik-tuketimi", name="Yıllık elektrik tüketimi nasıl öğrenilir?",
         title="Yıllık elektrik tüketimi nasıl öğrenilir ve hesaplanır?",
         desc="Yıllık elektrik tüketimini faturadan ya da sayaçtan kWh olarak bulmanın iki yolu. Örnek hesap ve 3.000 kWh limitine ne kadar kaldığını görme.",
         body=lambda: sec(f'''<h1>Yıllık elektrik tüketimi nasıl öğrenilir?</h1>
<p>İki yolu var: faturalarındaki kWh'leri toplamak ya da sayacın iki endeksini birbirinden çıkarmak. TL tutarına değil, <strong>kWh</strong> yazan satıra bak.</p>
<h2>1. Faturadan</h2><ol><li>Bu yılın faturalarını aç. Kâğıt fatura yoksa elektrik şirketinin uygulamasındaki ya da sitesindeki geçmiş faturalar da olur.</li><li>Her faturada dönem tüketimini (kWh) bul.</li><li>Ocak'tan bugüne kadar hepsini topla.</li></ol>
<h2>2. Sayaçtan</h2><p>Bugünkü endeksten yıl başındaki endeksi çıkar. Yıl başındaki değer, Ocak faturanda ilk endeks ya da son endeks olarak yazar.</p>
{table(["Örnek", "kWh"], [("Bugünkü endeks", "18.540"), ("Yıl başındaki endeks", "16.390"), ("Bu yılki tüketim", "2.150"), ("3.000 kWh'ye kalan", "850")])}{CALC}''')
         + sec('''<h2 class="first">Yıl sonunu tahmin et</h2><p>Kaba bir tahmin için: bugüne kadarki tüketimi geçen gün sayısına böl, 365 ile çarp. Kışın elektrikle ısınıyor ya da yazın klima çalıştırıyorsan bu tahmin şaşar. Geçen yılın aynı aylarına bakmak daha doğru sonuç verir.</p>
<h2>Şu an limite göre neredesin?</h2><p>Yılı 3.000 kWh'nin altında bitirmek için eşit dağılımda ay sonu toplamların şu değerlerin altında kalmalı:</p>''' + table(["Ay sonu", "Yıl başından beri toplam"], [("Mart", "750 kWh"), ("Haziran", "1.500 kWh"), ("Eylül", "2.250 kWh"), ("Aralık", "3.000 kWh")]) + '''<p>Üstündeysen panik yapma: kışın ısıtma için çok kullandıysan yazın geri kazanabilirsin. Önemli olan yıl sonundaki toplam.</p>'''),
         faq=[("Fatura dönemi iki aya yayılıyorsa ne yapmalıyım?", "Kendi takibin için kWh'yi günlere bölebilirsin. Şirketin hesabında ise okuma ve fatura tarihi esas alınabilir, bu yüzden sınıra yakınsan bir ay pay bırak."),
              ("Sayaç değiştiyse ne olur?", "Eski sayacın son endeksine kadarki tüketimle yeni sayacın tüketimini ayrı hesaplayıp topla.")],
         src=[SSS, TEBLIG]),
    dict(slug="elektrik-kademe", name="Elektrik kademe sınırı ve yıllık limit",
         title="Elektrik kademe sınırı 2026: günlük 8 kWh, ayda kaç kWh?",
         desc="Evlerde elektrik kademesi günlük ortalama 8 kWh'de değişiyor: 30 günlük faturada 240 kWh. Kademe hesaplama ve yıllık 3.000 kWh limitinden farkı.",
         body=lambda: sec(f'''<h1>Elektrik kademe sınırı kaç kWh?</h1>
<p>Tek zamanlı mesken tarifesinde sınır <strong>günlük ortalama 8 kWh</strong>. Faturandaki gün sayısıyla çarpılır; yalnızca sınırı aşan kısma yüksek kademe fiyatı uygulanır.</p>
{table(["Fatura dönemi", "Düşük kademe sınırı"], [(f"{d} gün", f"{8 * d} kWh") for d in (28, 30, 31, 35)])}
<h2>Kademe hesaplama</h2>{TIER_FORM}''')
         + sec(f'''<h2 class="first">Kademe fiyatları</h2>{table(["Mesken, tek zamanlı", "Enerji", "Dağıtım", "Toplam (vergiler hariç)"], [
 ("8 kWh/gün ve altı", "0,494 TL", "2,425 TL", f"{tr(LOW, 3)} TL/kWh"), ("8 kWh/gün üstü", "1,896 TL", "2,425 TL", f"{tr(HIGH, 3)} TL/kWh")])}<p class="muted small">4 Nisan 2026'dan itibaren geçerli tablo. Yeni tablo yayımlanırsa değişir.</p>''')
         + sec(f'''<h2 class="first">Kademe ile yıllık limit aynı şey değil</h2>{table(["", "Kademe", "Yıllık limit"], [
 ("Neye bakar?", "Tek faturanın günlük ortalamasına", "Takvim yılının toplamına"), ("Sınır", "Günde 8 kWh", "2027'de 3.000 kWh"), ("Aşınca", "Yalnızca aşan kısım pahalı", "Tarife değişir, tüm tüketimi etkiler")])}
<p>Yıllık limit günde {tr(3000 / 365, 1)} kWh'ye denk geliyor, yani iki sınır birbirine çok yakın. Faturalarında sık sık yüksek kademe görüyorsan yıllık limite de yaklaşıyor olabilirsin.</p>{CALC}'''),
         cta="Elektrik Limiti yıllık limitini takip eder: kalan kWh, aşacağın ay ve yüksek tarifenin başlangıç tarihi. Kademe hesabı bu sayfada, uygulamada yok.",
         faq=[("30 günlük faturada düşük kademe kaç kWh?", "240 kWh. 241. kWh'den itibaren yalnızca aşan kısım yüksek kademeden hesaplanır."),
              ("Üç zamanlı tarifede kademe var mı?", "4 Nisan 2026 tablosundaki kademe notu tek zamanlı tüketiciler için. Çok zamanlı tarifede gündüz, puant ve gece fiyatları uygulanır.")],
         src=[TARIFE, K2027], js=True),
    dict(slug="3000-kwh-kac-tl", name="3.000 kWh kaç TL eder?",
         title="3.000 kWh elektrik kaç TL? Aylık ve yıllık hesap (2026)",
         desc="3.000 kWh elektriğin ulusal tarifeyle aylık ve yıllık tutarı, 100 ile 400 kWh arası fatura örnekleri ve neden yüksek tarifede sabit fiyat olmadığı.",
         body=lambda: sec(f'''<h1>3.000 kWh elektrik kaç TL?</h1>
<p>Yıl içinde eşit dağılırsa ulusal tarifeyle <strong>yaklaşık {tr(round(cost(250) * 12, -1))} TL</strong>, yani ayda {tr(cost(250))} TL civarı. Bu tutara vergiler dahil değil. Hesap, 4 Nisan 2026 tarife tablosuna ve 30 günlük faturaya göre.</p>
{table(["Aylık tüketim", "Yılda", "Aylık tutar (vergiler hariç)", "2027 limiti"], [
 (f"{m} kWh", f"{tr(m * 12)} kWh", f"{tr(cost(m))} TL", "Altında" if m * 12 < 3000 else "Ulaşır") for m in (100, 150, 200, 240, 250, 300, 400)])}
<p class="muted small">Tablo, yıl boyunca ulusal tarifede kaldığını varsayar. Faturana ayrıca elektrik ve havagazı tüketim vergisi ile KDV eklenir.</p>{CALC}''')
         + sec('''<h2 class="first">Limiti aşınca tutar ne olur?</h2><p>Enerji bedeli piyasa maliyetine göre her ay yeniden hesaplanır. Bu yüzden önceden tek bir TL değeri yazmak doğru olmaz. En iyi tahmin, yüksek tarifeye geçmiş birinin son faturasındaki birim fiyatı kullanmaktır. Dağıtım bedeli iki tarifede de aynı.</p><p>Formülü <a href="/elektrik-limiti/son-kaynak-tedarik-tarifesi/">SKTT sayfasında</a> anlattık.</p>'''),
         faq=[("1 kWh elektrik kaç TL?", f"Evlerde günlük 8 kWh'ye kadar {tr(LOW, 2)} TL, üstü {tr(HIGH, 2)} TL. Dağıtım bedeli dahil, vergiler hariç (4 Nisan 2026 tablosu)."),
              ("Ayda 250 kWh kullanırsam limiti aşar mıyım?", "12 ay boyunca tam 250 kWh kullanırsan yılı 3.000 kWh ile kapatır ve limite ulaşmış olursun. Altında kalmak için ortalaman 250'nin altında olmalı.")],
         src=[TARIFE, SSS, K2027]),
    dict(slug="kac-kwh-yakar", name="Bu cihaz kaç kWh yakar?",
         title="Klima, ısıtıcı, fırın kaç kWh yakar? Cihaz tüketim hesaplama",
         desc="Cihazın watt değerini ve günde kaç saat çalıştığını yaz, ayda kaç kWh yaktığını ve 3.000 kWh'lik yıllık limitin ne kadarını kullandığını gör.",
         body=lambda: sec(f'''<h1>Bu cihaz kaç kWh yakar?</h1>
<p>Watt değerini çalıştığı saatle çarp, 1.000'e böl. Örneğin 2.000 watt'lık bir ısıtıcı günde 5 saat çalışırsa 10 kWh eder; 30 günde 300 kWh. Tek başına yıllık limitin onda biri.</p>{DEVICE_FORM}''')
         + sec(f'''<h2 class="first">Aynı cihaz, farklı süreler</h2>{table(["30 günde", "Günde 2 saat", "Günde 5 saat", "Günde 8 saat"], [
 (f"{tr(w)} watt", *[f"{tr(w * h * 30 / 1000)} kWh" for h in (2, 5, 8)]) for w in (100, 500, 1000, 1500, 2000, 2500)])}
<h2>Watt değerini nerede bulurum?</h2><ul><li>Cihazın arkasındaki ya da altındaki etikette "W" veya "kW" yazar. 1 kW, 1.000 watt'tır.</li><li>Klimada soğutma gücüne değil, <strong>elektrik giriş gücüne</strong> bak. BTU elektrik tüketimi değildir.</li><li>Klima, buzdolabı ve fırın sürekli tam güçte çalışmaz. Gerçek tüketim bu hesabın altında kalabilir.</li><li>Enerji etiketi varsa üstündeki kWh değeri daha güvenilirdir.</li></ul>{CALC}'''),
         faq=[("Klima ayda kaç kWh yakar?", "Giriş gücüne ve saatine bağlı. Ortalama 1.000 watt çeken bir klima günde 8 saat çalışırsa 30 günde 240 kWh eder."),
              ("3.000 kWh limiti için günde kaç kWh kullanabilirim?", f"Tüm ev için günde ortalama en çok {tr(8.2, 1)} kWh.")],
         src=[K2027], js=True),
    dict(slug="yuksek-tarifeden-cikis", name="Yüksek tarifeden nasıl çıkılır?",
         title="Yüksek elektrik tarifesinden (SKTT) nasıl çıkılır?",
         desc="Son kaynak tedarik tarifesinden normal tarifeye dönmenin şartı: yıllık tüketimin sonraki yılın limitinin altında kalması. Tarihler ve diğer yol.",
         body=lambda: sec('''<h1>Yüksek tarifeden nasıl çıkılır?</h1>
<p>Bir takvim yılındaki tüketimin, <strong>sonraki yıl için belirlenen limitin</strong> altında kalırsa normal (ulusal) tarifeye dönersin. EPDK'ya göre bu geçişte hak ya da hizmet kaybı olmaz.</p>'''
 + table(["Bu yılın tüketimi", "Bakılan limit", "Sonuç"], [("2026'da 2.900 kWh", "2027 limiti: 3.000", "2027'de normal tarife"), ("2026'da 3.400 kWh", "2027 limiti: 3.000", "2027'de yüksek tarife"), ("2027'de 2.900 kWh", "2028 limiti: henüz belli değil", "Limit açıklanınca belli olur")])
 + '''<p>Yani 2027'de 3.000 kWh'nin altında kalman 2028 için tek başına yetmeyebilir: 2028 limiti daha düşük belirlenirse ona bakılır. 2026 ve 2027 limitleri bir önceki yılın 31 Ekim'inde Resmî Gazete'de yayımlandı.</p>''' + CALC)
         + sec('''<h2 class="first">Diğer yol: ikili anlaşma</h2><p>Lisanslı bir tedarik şirketiyle anlaşırsan elektriğini SKTT yerine anlaştığın fiyattan alırsın. Daha ucuz olacağı kesin değil. İmzadan önce birim fiyatı, süreyi ve cayma şartını son faturandaki SKTT fiyatıyla karşılaştır.</p>
<h2>Tekrar aşarsan</h2><p>Daha önce yüksek tarifeye geçmiş bir abone limiti yeniden aşarsa üç ay beklenmez, tarife hemen uygulanır.</p>'''),
         faq=[("Yıl ortasında tüketimimi azaltırsam hemen çıkar mıyım?", "Hayır, EPDK'nın yazdığı şart takvim yılının toplamına bakıyor. Yıl içinde çıkış için ayrı bir yol belirtilmiyor."),
              ("Taşınırsam ne olur?", "Tebliğde tüketim, abonenin kullanım yerindeki sözleşmesine göre değerlendiriliyor. Taşınmanın toplamı sıfırlayıp sıfırlamadığını açıkça yazan resmî bir kaynak bulamadık; yeni aboneliği açarken şirkete sor.")],
         src=[SSS, K2027, TEBLIG]),
]

ICON = '<svg width="30" height="30" viewBox="0 0 30 30" aria-hidden="true"><rect x="1" y="1" width="28" height="28" rx="8" fill="none" stroke="#7CF2C4" stroke-width="2"/><path d="M10 10l-4 5 4 5M20 10l4 5-4 5" stroke="#7CF2C4" stroke-width="2.2" fill="none" stroke-linecap="round" stroke-linejoin="round"/><circle cx="15" cy="15" r="2" fill="#7CF2C4"/></svg>'
APP_TEXT = "Faturalarını ekle; Elektrik Limiti kalan kWh'yi, limiti aşacağın ayı ve yüksek tarifenin başlangıç tarihini göstersin. Hesap açmak yok, reklam yok."


def page(p):
    checked = CHECKED_PRICES if TARIFE in p["src"] else CHECKED
    url = f"{BASE}/elektrik-limiti/{p['slug']}/"
    graph = [
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Elektrik Limiti", "item": f"{BASE}/elektrik-limiti/"},
            {"@type": "ListItem", "position": 2, "name": p["name"], "item": url}]},
        {"@type": "Article", "headline": p["title"], "description": p["desc"], "inLanguage": "tr", "mainEntityOfPage": url,
         "datePublished": sitemap.first_date(ROOT, f"elektrik-limiti/{p['slug']}/index.html"), "dateModified": UPDATED, "image": f"{BASE}/assets/img/og-elektrik-limiti.png",
         "author": {"@type": "Organization", "name": "We Code Future", "url": BASE + "/"},
         "publisher": {"@type": "Organization", "name": "We Code Future", "url": BASE + "/"}},
        {"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in p["faq"]]}]
    ld = json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False).replace("</", "<\\/")
    body = p["body"]()
    body += sec('<h2 class="first">Sık sorulanlar</h2>' + "".join(f"<h3>{e(q)}</h3><p>{e(a)}</p>" for q, a in p["faq"]))
    body += sec(f'<h2 class="first">iPhone\'unda takip et</h2><p>{e(p.get("cta", APP_TEXT))}</p><div class="doc-actions"><a class="btn btn-primary" href="https://apps.apple.com/app/id{APP_ID}?pt=129851323&amp;ct=rehber-{p["slug"][:22]}&amp;mt=8">App Store\'dan indir</a></div>')
    body += sec('<h2 class="first">Diğer rehberler</h2>' + links(p["slug"]))
    body += sec('<h2 class="first">Kaynaklar</h2><ul class="sources">' + "".join(f'<li><a href="{e(u)}" rel="noopener">{e(n)}</a></li>' for n, u in p["src"])
                + f'</ul><p class="muted small">Son kontrol: {checked}. Bilgilendirme amaçlıdır; kesin tespiti dağıtım şirketin yapar. We Code Future\'ın EPDK, Bakanlık ya da elektrik şirketleriyle bağlantısı yoktur.</p>')
    script = '<script src="/elektrik-limiti/araclar.js?v=1" defer></script>\n' if p.get("js") else ""
    html = f"""<!doctype html>
<html lang="tr">
<head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(p['title'])}</title>
<meta name="description" content="{e(p['desc'])}">
<meta name="theme-color" content="#0A0E13">
<meta name="apple-itunes-app" content="app-id={APP_ID}">
<link rel="canonical" href="{url}">
<meta property="og:type" content="article">
<meta property="og:locale" content="tr_TR">
<meta property="og:site_name" content="We Code Future">
<meta property="og:url" content="{url}">
<meta property="og:title" content="{e(p['title'])}">
<meta property="og:description" content="{e(p['desc'])}">
<meta property="og:image" content="{BASE}/assets/img/og-elektrik-limiti.png">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="icon" href="/favicon-32.png" sizes="32x32" type="image/png">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<link rel="stylesheet" href="/style.css?v=6">
<link rel="stylesheet" href="/clinical-hours-log/guides.css?v=3">
<script type="application/ld+json">{ld}</script>
</head>
<body class="t-elektrik">
<header class="wrap site-header">
<a class="brand" href="/">
{ICON}
we code future</a>
<nav class="nav" aria-label="Elektrik Limiti"><a href="/elektrik-limiti/">/hesapla</a><a href="/elektrik-limiti/support/#tr">/destek</a></nav>
</header>

<main class="doc">
<p class="trail mono"><a href="/elektrik-limiti/">Elektrik Limiti</a></p>
{body}
</main>

<footer class="site-footer">
<div class="wrap">
<span>We Code Future, Cumhur Çetinkaya'nın bağımsız geliştirici olarak kullandığı stüdyo adıdır. © 2026</span>
<span class="foot-links"><a href="/elektrik-limiti/">Elektrik Limiti</a><a href="/elektrik-limiti/support/#tr">Destek</a><a href="/elektrik-limiti/privacy/#tr">Gizlilik</a></span>
<a class="mono" href="mailto:destek@wecodefuture.net">destek@wecodefuture.net</a>
</div>
</footer>
{script}</body></html>
"""
    d = OUT / p["slug"]
    d.mkdir(parents=True, exist_ok=True)
    (d / "index.html").write_text(html, encoding="utf-8")


def links(skip=None):
    return "<ul>" + "".join(f'<li><a href="/elektrik-limiti/{p["slug"]}/">{e(p["name"])}</a></li>' for p in PAGES if p["slug"] != skip) + "</ul>"


def main():
    for p in PAGES:
        assert len(p["title"]) <= 60 and 110 <= len(p["desc"]) <= 155, (p["slug"], len(p["title"]), len(p["desc"]))
        page(p)
    urls = sitemap.write(ROOT, BASE)
    print(f"{len(PAGES)} guides, {urls} urls in sitemap")


if __name__ == "__main__":
    main()
