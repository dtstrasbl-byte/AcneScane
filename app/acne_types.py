"""Informasi jenis acne + saran perawatan.

Dipakai website untuk menampilkan penjelasan hasil deteksi.
Disclaimer: informasi bersifat edukatif, bukan pengganti diagnosis dokter.
"""

from __future__ import annotations

ACNE_TYPES: dict[str, dict] = {
    "Blackheads": {
        "id": "blackheads",
        "nama_ilmiah": "Comedo Hitam (Open Comedones)",
        "ringkasan": (
            "Pori tersumbat oleh keratin dan minyak yang tereksposasi terhadap udara, "
            "sehingga mengalami oksidasi dan berubah warna menjadi hitam."
        ),
        "ciri_ciri": [
            "Tonjolan kecil berwarna hitam atau gelap",
            "Ukuran sekitar 1-2 mm, relatif datar dan tidak kemerahan",
            "Umumnya berada di hidung, dahi, dan dagu",
            "Tidak terasa nyeri dan jarang bengkak",
        ],
        "penyebab": [
            "Produksi sebum (minyak kulit) yang berlebih",
            "Pori-pori tersumbat keratin, sisa riasan, atau sel kulit mati",
            "Faktor genetik dan perubahan hormon",
        ],
        "perawatan": [
            "Cuci wajah 2 kali sehari dengan pembersih gentle",
            "Gunakan salicylic acid 0,5-2% atau adapalene 0,1%",
            "Pilih moisturizer oil-free agar kulit tidak semakin berminyak",
            "Hindari scrubbing keras dan memencet comedone",
        ],
        "tingkat": "Ringan",
        "warna_tingkat": "#2ecc71",
    },
    "Cyst": {
        "id": "cyst",
        "nama_ilmiah": "Nodul atau Kista (Acne Nodularis)",
        "ringkasan": (
            "Lesi inflamed yang besar dan bernanah di jaringan lebih dalam kulit. "
            "Termasuk jenis acne yang paling berat dan paling berisiko meninggalkan bekas luka."
        ),
        "ciri_ciri": [
            "Benjolan besar, keras, dan terasa nyeri",
            "Berada jauh di bawah permukaan kulit",
            "Dapat bertahan berminggu-minggu hingga berbulan-bulan",
            "Sering meninggalkan bekas luka permanen",
        ],
        "penyebab": [
            "Peradangan folliculitis yang berlangsung lama",
            "Infeksi bakteri Cutibacterium acnes",
            "Pendorongan hormon yang kuat",
            "Penggunaan produk kosmetik yang iritatif",
        ],
        "perawatan": [
            "Segera konsultasi ke dokter kulit",
            "Terapi antibiotik topikal atau oral bila ada infeksi",
            "Retinoid oral (isotretinoin) untuk kasus berulang atau luas",
            "Jangan dipecahkan sendiri, drainase harus oleh tenaga medis",
        ],
        "tingkat": "Berat",
        "warna_tingkat": "#e74c3c",
    },
    "Papules": {
        "id": "papules",
        "nama_ilmiah": "Papula (Papule)",
        "ringkasan": (
            "Benjolan kecil kemerahan tanpa nanah yang menandakan peradangan "
            "ringan sampai menengah pada folikel rambut."
        ),
        "ciri_ciri": [
            "Benjolan kecil dengan diameter di bawah 5 mm",
            "Warna merah tanpa nanah di bagian atas",
            "Agak tender ketika disentuh",
            "Sering muncul di dahi dan pelipis",
        ],
        "penyebab": [
            "Reaksi inflamasi pada folikel rambut",
            "Bakteri Cutibacterium acnes berkembang biak",
            "Iritasi akibat produk haircare atau kosmetik",
        ],
        "perawatan": [
            "Cuci wajah dengan pembersih lembut 2 kali sehari",
            "Oleskan benzoyl peroxide 2,5-5% pada bagian yang terkena",
            "Antibiotik topikal seperti clindamycin bila tetap berulang",
            "Pilih produk non-comedogenic dan hypoallergenic",
        ],
        "tingkat": "Sedang",
        "warna_tingkat": "#f39c12",
    },
    "Pustules": {
        "id": "pustules",
        "nama_ilmiah": "Pustula (Pustule)",
        "ringkasan": (
            "Benjolan kemerahan yang mengandung nanah. Nanah terbentuk ketika "
            "bakteri dan sel darah putih berkumpul di dalam folikel rambut."
        ),
        "ciri_ciri": [
            "Benjolan merah dengan pusat putih atau kuning berisi nanah",
            "Ukuran umumnya lebih besar daripada papula",
            "Cenderung nyeri dan dapat pecah dengan sendirinya",
            "Berisiko menjadi bekas luka bila digaruk",
        ],
        "penyebab": [
            "Bakteri Cutibacterium acnes berkembang biak cepat",
            "Respons peradangan folliculitis",
            "Kelembapan berlebih dan gesekan, misalnya saat memakai helm atau masker",
        ],
        "perawatan": [
            "Oleskan benzoyl peroxide 2,5-5% pada pagi dan malam hari",
            "Antibiotik topikal bila acne sering berulang",
            "Jaga kebersihan handuk dan sarung bantal, ganti secara rutin",
            "Konsumsi air putih cukup dan perbanyak konsumsi sayur",
        ],
        "tingkat": "Sedang",
        "warna_tingkat": "#e67e22",
    },
    "Whiteheads": {
        "id": "whiteheads",
        "nama_ilmiah": "Komedo Putih (Closed Comedones)",
        "ringkasan": (
            "Pori tersumbat namun tetap tertutup lapisan kulit, sehingga "
            "isinya tidak mengalami oksidasi dan tampak putih atau krem."
        ),
        "ciri_ciri": [
            "Benjolan kecil berwarna putih atau krem",
            "Kulit di sekitarnya tidak kemerahan",
            "Sering ditemukan di dahi dan dagu",
            "Tidak nyeri dan sulit dikeluarkan",
        ],
        "penyebab": [
            "Pori tertutup keratin dan minyak",
            "Penggunaan produkKosmetik yang mengandung bahan comedogenic",
            "Akumulasi sel kulit mati",
        ],
        "perawatan": [
            "Gunakan salicylic acid (BHA) 0,5-2% atau adapalene",
            "Pembersih dengan glycolic acid (AHA)",
            "Hindari produk yang terlalu berminyak",
            "Ganti sarung bantal dan handuk secara rutin",
        ],
        "tingkat": "Ringan",
        "warna_tingkat": "#2ecc71",
    },
}

DISCLAIMER = (
    "Hasil deteksi ini merupakan perkiraan berbasis machine learning dan bukan "
    "diagnosis medis. Untuk memastikan diagnosis dan mendapatkan penanganan yang "
    "tepat, konsultasikan ke dokter atau dermatolog."
)


def get_acne_type(label: str) -> dict:
    """Ambil info jenis acne; fallback supaya frontend tidak pernah error."""
    info = ACNE_TYPES.get(label)
    if info:
        return {"label": label, **info}
    return {
        "label": label,
        "id": label.lower(),
        "nama_ilmiah": label,
        "ringkasan": "Jenis acne ini tidak ada dalam referensi aplikasi.",
        "ciri_ciri": [],
        "penyebab": [],
        "perawatan": [],
        "tingkat": "Tidak diketahui",
        "warna_tingkat": "#95a5a6",
    }
