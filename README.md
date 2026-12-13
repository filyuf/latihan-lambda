# AWS Lambda CRUD with DynamoDB

Arsitektur proyek:

```text
Postman
   |
   v
API Gateway (HTTP API)
   |
   v
AWS Lambda (Python)
   |
   v
Amazon DynamoDB
```

Contoh ini menggunakan **satu fungsi Lambda** untuk menangani operasi Create, Read, Update, dan Delete (CRUD).

## 1. Struktur DynamoDB

Buat tabel DynamoDB dengan konfigurasi berikut:

| Pengaturan | Nilai |
|---|---|
| Table name | `Items` |
| Partition key | `id` |
| Key type | `String` |

Contoh data:

```json
{
  "id": "a1b2c3",
  "name": "Laptop",
  "description": "Laptop untuk kebutuhan kuliah"
}
```

Tidak perlu membuat sort key.

## 2. Kode Lambda (`lambda_function.py`)

Atur runtime Lambda ke **Python 3.12** (atau runtime Python yang tersedia)

## 3. Konfigurasi Lambda

1. Buka **AWS Lambda** dan pilih **Create function**.
2. Pilih *Author from scratch*.
3. Isi nama fungsi, misalnya `items-crud-lambda`.
4. Pilih runtime Python.
5. Tempel kode di atas ke `lambda_function.py`, lalu pilih **Deploy**.
6. Pada **Configuration → Environment variables**, tambahkan:

| Key | Value |
|---|---|
| `TABLE_NAME` | `Items` |

## 4. Konfigurasi API Gateway

Gunakan **API Gateway → HTTP API**.

1. Buat HTTP API baru.
2. Tambahkan integrasi Lambda dan pilih `items-crud-lambda`.
3. Buat route berikut dan arahkan semuanya ke Lambda yang sama:

| Method | Route | Fungsi |
|---|---|---|
| `POST` | `/items` | Create |
| `GET` | `/items` | Read all |
| `GET` | `/items/{id}` | Read by ID |
| `PUT` | `/items/{id}` | Update |
| `DELETE` | `/items/{id}` | Delete |

4. Buat atau gunakan stage, misalnya `$default`, dan aktifkan auto-deploy jika tersedia.
5. Salin **Invoke URL** API. Contoh bentuk URL: `https://abc123.execute-api.ap-southeast-1.amazonaws.com`.

Pastikan API Gateway menggunakan Lambda proxy integration dan payload format **2.0**. Kode di atas mendukung format HTTP API 2.0 serta format REST API proxy umum.

## 5. Pengujian menggunakan Postman

Ganti `BASE_URL` dengan Invoke URL API Gateway milikmu.

### A. CREATE — menambahkan data

- Method: `POST`
- URL: `BASE_URL/items`
- Body → raw → JSON:

```json
{
  "name": "Laptop",
  "description": "Laptop untuk kebutuhan kuliah"
}
```

Contoh response:

```json
{
  "message": "Data berhasil ditambahkan.",
  "data": {
    "id": "UUID-yang-dibuat-otomatis",
    "name": "Laptop",
    "description": "Laptop untuk kebutuhan kuliah",
    "createdAt": "2026-12-13T05:00:00+00:00"
  }
}
```

Simpan nilai `id` dari response untuk pengujian berikutnya.

### B. READ ALL — mengambil seluruh data

- Method: `GET`
- URL: `BASE_URL/items`

Tidak memerlukan request body.

### C. READ BY ID — mengambil data berdasarkan ID

- Method: `GET`
- URL: `BASE_URL/items/{id}`

Ganti `{id}` dengan ID yang diperoleh dari proses Create.

### D. UPDATE — memperbarui data

- Method: `PUT`
- URL: `BASE_URL/items/{id}`
- Body → raw → JSON:

```json
{
  "name": "Laptop ASUS",
  "description": "Laptop untuk kuliah dan pemrograman"
}
```

Update bersifat parsial. Kamu juga dapat mengirim hanya `name` atau hanya `description`.

### E. DELETE — menghapus data

- Method: `DELETE`
- URL: `BASE_URL/items/{id}`

Tidak memerlukan request body.

## 6. Ringkasan Endpoint

| Operasi | Method | Endpoint |
|---|---|---|
| Create | POST | `/items` |
| Read all | GET | `/items` |
| Read by ID | GET | `/items/{id}` |
| Update | PUT | `/items/{id}` |
| Delete | DELETE | `/items/{id}` |

## 7. Catatan Penting

- Lambda dan DynamoDB harus berada pada region yang sesuai. Pastikan region pada resource dan konfigurasi AWS-mu benar.
- `Scan` membaca seluruh item dalam tabel dan dapat menjadi mahal/lambat saat data bertambah. Untuk aplikasi besar, pertimbangkan pola query dengan partition key yang sesuai.
- Fungsi ini menggunakan `id` sebagai partition key dan UUID dibuat otomatis ketika Create.
- Jangan menaruh AWS Access Key dan Secret Key di dalam kode Lambda. Gunakan IAM execution role.
- Header `Access-Control-Allow-Origin: *` pada contoh ini ditujukan untuk latihan. Untuk aplikasi sungguhan, batasi origin sesuai domain frontend.
- Contoh ini belum menggunakan autentikasi/otorisasi. Jika API dipublikasikan, tambahkan mekanisme keamanan yang sesuai.
- Untuk kebutuhan produksi, tambahkan validasi input lebih lengkap, logging terstruktur, dan penanganan error yang lebih spesifik.

## 8. Alur Kerja

1. Client mengirim request melalui Postman.
2. API Gateway menerima request berdasarkan method dan route.
3. API Gateway meneruskan event ke Lambda.
4. Lambda membaca method, path, dan body request.
5. Lambda menjalankan operasi pada DynamoDB.
6. DynamoDB mengembalikan hasil ke Lambda.
7. Lambda mengirim response JSON melalui API Gateway ke Postman.
