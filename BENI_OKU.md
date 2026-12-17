# Portföyüm kurulumu (bir kerelik, yaklaşık 10 dakika)

Uygulama GitHub'da ücretsiz çalışır. Fiyatları GitHub her 15 dakikada bir kendisi çeker,
sen sadece iPhone'dan açarsın. Portföy bilgilerin yalnızca kendi telefonunda durur,
GitHub'a gitmez.

## 1. Depoyu oluştur
1. github.com'a gir, sağ üstteki **+** düğmesinden **New repository** seç.
2. Ad olarak `portfoy` yaz, **Public** seç (ücretsiz sayfa yayını için gerekli), **Create repository**'ye bas.

## 2. Dosyaları yükle
1. Bu klasörün içindeki her şeyi bilgisayarına çıkar.
2. Yeni deponun sayfasında **uploading an existing file** bağlantısına tıkla.
3. Klasörün **içindekileri** (index.html, araclar, .github, veri, logo, takip.txt ve diğerleri)
   sürükleyip bırak, sonra **Commit changes**'e bas.
   - `.github` klasörü Windows'ta gizli görünebilir. Görünmüyorsa klasör seçeneklerinden
     gizli dosyaları göster ya da GitHub'da **Add file > Create new file** ile
     `.github/workflows/guncelle.yml` dosyasını oluşturup içeriğini yapıştır.

## 3. Sayfa yayınını aç
1. Depoda **Settings > Pages** bölümüne gir.
2. **Source** kısmında **GitHub Actions**'ı seç.
3. **Actions** sekmesine geç, **Fiyatları güncelle ve yayınla** işini seç, **Run workflow**'a bas.
   İlk çalışma birkaç dakika sürer (hisse geçmişi ve logolar iner).

Bittiğinde adresin şu olur: `https://KULLANICI_ADIN.github.io/portfoy/`

## 4. iPhone'a ekle
1. Bu adresi iPhone'da **Safari** ile aç.
2. Paylaş düğmesine bas, **Ana Ekrana Ekle**'yi seç.
Artık uygulama gibi açılır.

## 5. Fon ve hisse geçmişi
Grafiğin baştan bugüne doğru çizilmesi için portföyündeki **fon kodlarını** ve hisseleri
`takip.txt` dosyasına her satıra bir kod olacak şekilde yaz (GitHub'da dosyayı açıp kalem
simgesine bas). Kaydettiğinde birkaç dakika içinde geçmiş fiyatlar gelir.
Uygulama eksik kodu görürse sana zaten hatırlatır ve dosyayı açan bir düğme gösterir.

## Bilmen gerekenler
- Hisse fiyatları borsa açıkken yaklaşık 15 dakika gecikmelidir.
- Fon fiyatları TEFAS'tan günde iki kez gelir.
- Verilerin yalnızca telefonundadır. **Ayarlar > Yedek** ile arada bir yedek al.
- Fiyat kaynaklarından biri değişirse **Ayarlar > Veri kaynakları** kısmında "Sorun var" görünür.

## Açılış şifresi
- İlk açılışta uygulama senden bir şifre belirlemeni ister. Sonra her açılışta ve uygulama
  1 dakikadan uzun arka planda kalınca şifre sorar.
- Ayarlar > Açılış şifresi bölümünden değiştirebilir, kaldırabilir ya da "Şimdi kilitle" diyebilirsin.
- Şifre yalnızca telefonunda saklanır, geri getirilemez. Unutursan "Şifremi unuttum" ile
  sıfırlarsın; bu, telefondaki portföyleri siler. Bu yüzden arada bir yedek al.
- Bu bir ekran kilididir: adresi açan biri yine boş bir uygulama görür, senin verilerine ulaşamaz,
  çünkü veriler zaten sadece senin telefonunda.
