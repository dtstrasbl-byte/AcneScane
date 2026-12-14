# Naskah Bacaan Video Presentasi — Rencana Proyek AcneScan

File presentasi: `AcneScan_Rencana_Projek.pptx` (9 slide, naskah ini juga sudah disematkan langsung di bagian **Speaker Notes / Catatan Pembicara** tiap slide).

Estimasi durasi: **4–5 menit** dengan tempo bicara santai dan jelas.

---

## Slide 1 — Judul / Pembukaan (~25 detik)
> Assalamualaikum warahmatullahi wabarakatuh / Selamat pagi Bapak/Ibu Dosen dan teman-teman.
>
> Perkenalkan, saya **[Nama Anda]** dengan NIM **[NIM Anda]**.
>
> Pada kesempatan kali ini, saya akan mempresentasikan rencana proyek untuk mata kuliah Computer Vision yang berjudul **"AcneScan: Sistem Deteksi dan Klasifikasi Jenis Jerawat Berbasis Deep Learning Menggunakan EfficientNetB0"**.
>
> Secara singkat, proyek ini merupakan rancangan aplikasi web yang dapat membantu pengguna mengenali jenis jerawat dari foto wajah secara otomatis dan edukatif.

---

## Slide 2 — Latar Belakang & Tujuan Proyek (~35 detik)
> Latar belakang proyek ini berangkat dari permasalahan yang sering terjadi di masyarakat.
>
> Pertama, banyak jenis jerawat yang secara visual terlihat hampir sama bagi mata awam—misalnya membedakan *papules* dengan *pustules*, atau komedo terbuka dan tertutup. Akibatnya, seseorang bisa salah memilih produk perawatan dan justru memperparah kondisi kulit, terutama untuk jenis jerawat berat seperti *cyst*.
>
> Oleh karena itu, tujuan proyek ini adalah merancang sistem bernama **AcneScan**:
> 1. Membangun model klasifikasi citra berbasis Deep Learning menggunakan arsitektur **EfficientNetB0** untuk mengenali 5 jenis jerawat.
> 2. Mengintegrasikan model tersebut ke dalam aplikasi web berbasis **FastAPI** yang mudah digunakan.
> 3. Menampilkan hasil prediksi beserta persentase keyakinan dan informasi edukatif mengenai ciri, penyebab, serta saran perawatannya.
>
> Sebagai batasan, sistem ini bersifat alat bantu edukatif, bukan pengganti diagnosis medis dokter kulit.

---

## Slide 3 — 5 Kelas Jenis Acne yang Akan Dideteksi (~35 detik)
> Pada proyek ini, ruang lingkup klasifikasi difokuskan pada 5 jenis jerawat utama:
> 1. **Blackheads** atau komedo hitam, tingkat ringan, berupa pori tersumbat terbuka yang teroksidasi sehingga berwarna gelap.
> 2. **Whiteheads** atau komedo putih, tingkat ringan, berupa pori tersumbat tertutup yang tampak sebagai benjolan kecil berwarna putih atau krem.
> 3. **Papules**, tingkat sedang, berupa benjolan kecil kemerahan tanpa nanah akibat peradangan folikel.
> 4. **Pustules**, tingkat sedang, berupa benjolan kemerahan yang memiliki puncak putih atau kuning berisi nanah.
> 5. **Cyst** atau jerawat nodularis, tingkat berat, yaitu lesi meradang berukuran besar di lapisan dalam kulit yang disarankan untuk segera ditangani oleh dokter.
>
> Kelima kelas inilah yang nantinya menjadi label target pada model klasifikasi.

---

## Slide 4 — Rencana Dataset, Preprocessing & Augmentasi (~40 detik)
> Untuk melatih model, saya merencanakan penggunaan dataset citra jerawat dengan total **4.607 gambar** yang dibagi menjadi **2.768 data latih**, **921 data validasi**, dan **918 data uji**.
>
> Jika kita lihat pada grafik distribusi, empat kelas memiliki jumlah data sekitar seribu gambar lebih, namun kelas **Whiteheads** hanya berjumlah **299 gambar** total.
>
> Untuk mengatasi ketimpangan data atau *class imbalance* ini, pada proses training nanti akan diterapkan dua strategi:
> - Pertama, teknik **augmentasi citra** pada data latih seperti flip horizontal, rotasi, zoom, penyesuaian brightness, contrast, serta Gaussian noise agar variasi data lebih kaya dan mengurangi *overfitting*.
> - Kedua, menggunakan **`class_weight="balanced"`** sehingga kesalahan prediksi pada kelas minoritas seperti Whiteheads diberi bobot penalti lebih tinggi.
>
> Sedangkan untuk preprocessing, setiap gambar diseragamkan menjadi RGB ukuran **150×150 piksel** dengan nilai `float32` rentang `0` sampai `255` agar konsisten antara tahap training dan inferensi di web.

---

## Slide 5 — Rencana Arsitektur Model & Strategi Training (~40 detik)
> Selanjutnya adalah rencana arsitektur model Deep Learning yang digunakan.
>
> Saya memilih pendekatan Transfer Learning menggunakan **EfficientNetB0** yang sudah dilatih sebelumnya pada dataset ImageNet, karena arsitektur ini ringan namun memiliki akurasi ekstraksi fitur visual yang sangat baik.
>
> Alurnya dimulai dari input berukuran `150×150×3`, masuk ke layer augmentasi, lalu diekstraksi fiturnya oleh EfficientNetB0. Setelah itu, fitur diringkas melalui `GlobalAveragePooling2D` dan diteruskan ke dua lapisan `Dense` berukuran `1024` dan `512` neuron yang dilengkapi `BatchNormalization`, regularisasi L2, dan `Dropout` sebesar `0.6` dan `0.5` untuk mencegah *overfitting*. Terakhir, layer output `Softmax` menghasilkan probabilitas untuk 5 kelas jerawat.
>
> Pada konfigurasi training, saya merencanakan optimizer **Adam** dengan learning rate `1e-4` dan loss *categorical crossentropy*, disertai tiga callback yaitu `ModelCheckpoint`, `ReduceLROnPlateau`, dan `EarlyStopping`. Evaluasi nantinya tidak hanya melihat **Accuracy**, tetapi juga **Macro F1-Score** dan **Confusion Matrix** agar performa pada setiap kelas dapat terukur secara adil.

---

## Slide 6 — Rencana Arsitektur Sistem Web & Tech Stack (~35 detik)
> Agar model yang dilatih bisa langsung dimanfaatkan oleh pengguna, saya merancang arsitektur aplikasi web yang terbagi menjadi tiga lapisan:
>
> Pertama, lapisan **Frontend** menggunakan HTML, CSS, dan JavaScript murni tanpa framework eksternal agar ringan. Pengguna bisa *drag-and-drop* foto, melihat visualisasi tingkat keyakinan berupa *confidence ring*, serta menyimpan riwayat scan secara lokal di `localStorage` browser demi privasi.
>
> Kedua, lapisan **Backend** menggunakan **FastAPI** dan Uvicorn. Backend menyediakan API prediksi, pengecekan status model, serta validasi file gambar yang masuk (format JPG, PNG, WEBP, BMP maksimal 8 MB).
>
> Ketiga, lapisan **Inference Service** menggunakan TensorFlow/Keras, Pillow, dan NumPy dengan pola *singleton thread-safe* sehingga model hanya perlu dimuat sekali ke memori dan siap memproses prediksi dengan cepat.

---

## Slide 7 — Rancangan Fitur Utama Aplikasi AcneScan (~30 detik)
> Berikut adalah empat fitur utama yang dirancang dalam aplikasi AcneScan:
> 1. **Deteksi dan Pratinjau Foto**, di mana pengguna dapat memilih atau menyeret foto wajah close-up dengan validasi otomatis.
> 2. **Visualisasi Probabilitas**, yang menampilkan lingkaran persentase keyakinan (*confidence ring*), grafik probabilitas kelima kelas, serta selisih skor dengan kelas terdekatnya.
> 3. **Edukasi dan Referensi Jenis Acne**, yang langsung menampilkan ciri-ciri, penyebab, tingkat keparahan, serta saran perawatan kulit sesuai hasil deteksi.
> 4. **Riwayat Lokal dan Dashboard Performa**, sehingga pengguna dapat meninjau riwayat scan sebelumnya di browser sekaligus melihat transparansi performa model seperti akurasi, Macro F1, dan Confusion Matrix.

---

## Slide 8 — Tahapan Pelaksanaan & Pengujian Proyek (~30 detik)
> Untuk merealisasikan proyek ini, rencana pengerjaan dibagi menjadi empat tahapan utama:
> - **Tahap pertama**: Eksplorasi dan Kurasi Dataset, meliputi verifikasi struktur folder train, valid, dan test untuk 5 kelas serta uji coba awal di Jupyter Notebook.
> - **Tahap kedua**: Training dan Evaluasi Model menggunakan EfficientNetB0, augmentasi data, dan *class weight balanced*, lalu evaluasi pada 918 data uji.
> - **Tahap ketiga**: Pengembangan Aplikasi Web, mencakup pembuatan REST API dengan FastAPI, service inferensi, basis data edukasi perawatan jerawat, serta antarmuka interaktif.
> - **Tahap keempat**: Pengujian dan Dokumentasi, termasuk *smoke test* seluruh endpoint API, penyusunan laporan, flyer proyek, dan video demonstrasi akhir.

---

## Slide 9 — Penutup & Target Luaran (~20 detik)
> Sebagai penutup, rencana proyek **AcneScan** menggabungkan pendekatan Transfer Learning EfficientNetB0 untuk klasifikasi lima jenis jerawat dengan aplikasi web FastAPI yang praktis dan edukatif.
>
> Target luaran dari proyek ini meliputi model Deep Learning yang terlatih dan teruji, aplikasi web yang siap didemonstrasikan, flyer proyek, serta dokumentasi pengujian sistem.
>
> Demikian pemaparan rencana proyek yang akan saya buat. Mohon maaf apabila ada kekurangan dalam penyampaian, dan saya sangat terbuka atas masukan maupun saran dari Bapak/Ibu Dosen. Terima kasih. Wassalamualaikum warahmatullahi wabarakatuh.
